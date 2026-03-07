from langchain_chroma import Chroma
from langchain_core.documents import Document
from utils.config_handler import chroma_conf
from model.factory import embed_model
from langchain_text_splitters import RecursiveCharacterTextSplitter
from utils.path_tool import get_abs_path
from utils.file_handler import pdf_loader, txt_loader, md_loader, listdir_with_allowed_type, get_file_md5_hex
from utils.logger_handler import logger
import os


from concurrent.futures import ThreadPoolExecutor, as_completed

class VectorStoreService:
    def __init__(self):
        self.vector_store = Chroma(
            collection_name=chroma_conf["collection_name"],
            embedding_function=embed_model,
            persist_directory=get_abs_path(chroma_conf["persist_directory"]),
        )

        self.spliter = RecursiveCharacterTextSplitter(
            chunk_size=chroma_conf["chunk_size"],
            chunk_overlap=chroma_conf["chunk_overlap"],
            separators=chroma_conf["separators"],
            length_function=len,
        )

    def get_retriever(self):
        return self.vector_store.as_retriever(search_kwargs={"k": chroma_conf["k"]})

    def load_document(self, rebuild: bool = False, progress_callback=None):
        """
        从数据文件夹内读取数据文件，转为向量存入向量库
        要计算文件的MD5做去重
        :param rebuild: 是否强制重建向量库（清除原有数据）
        :param progress_callback: 进度回调函数，接收 (current, total, message)
        :return: None
        """
        import threading
        md5_lock = threading.Lock()
        
        if rebuild:
            try:
                # 1. 删除向量库中的所有数据
                # ChromaDB API: delete collection
                try:
                    self.vector_store.delete_collection()
                except Exception:
                    pass
                # 重新初始化 collection
                self.vector_store = Chroma(
                    collection_name=chroma_conf["collection_name"],
                    embedding_function=embed_model,
                    persist_directory=get_abs_path(chroma_conf["persist_directory"]),
                )
                
                # 重新创建 collection 确保存在
                try:
                    # Chroma 0.4.x+ 可能会延迟创建，这里强制初始化
                    if hasattr(self.vector_store, '_client'):
                        self.vector_store._client.get_or_create_collection(
                            name=chroma_conf["collection_name"],
                            embedding_function=embed_model
                        )
                except Exception:
                    pass

                # 2. 清空 MD5 记录文件
                open(get_abs_path(chroma_conf["md5_hex_store"]), "w", encoding="utf-8").close()
                logger.info("[加载知识库]已清空向量库和MD5记录，开始重建...")
            except Exception as e:
                logger.error(f"[加载知识库]重建失败：{str(e)}", exc_info=True)

        def check_md5_hex(md5_for_check: str):
            with md5_lock:
                if not os.path.exists(get_abs_path(chroma_conf["md5_hex_store"])):
                    # 创建文件
                    open(get_abs_path(chroma_conf["md5_hex_store"]), "w", encoding="utf-8").close()
                    return False            # md5 没处理过

                with open(get_abs_path(chroma_conf["md5_hex_store"]), "r", encoding="utf-8") as f:
                    for line in f.readlines():
                        line = line.strip()
                        if line == md5_for_check:
                            return True     # md5 处理过

                return False            # md5 没处理过

        def save_md5_hex(md5_for_check: str):
            with md5_lock:
                with open(get_abs_path(chroma_conf["md5_hex_store"]), "a", encoding="utf-8") as f:
                    f.write(md5_for_check + "\n")

        def get_file_documents(read_path: str):
            if read_path.endswith("txt"):
                return txt_loader(read_path)

            if read_path.endswith("pdf"):
                return pdf_loader(read_path)

            if read_path.endswith("md"):
                return md_loader(read_path)

            return []

        allowed_files_path: list[str] = listdir_with_allowed_type(
            get_abs_path(chroma_conf["data_path"]),
            tuple(chroma_conf["allow_knowledge_file_type"]),
        )
        
        total_files = len(allowed_files_path)
        processed_count = 0
        
        if progress_callback:
            progress_callback(0, total_files, "开始扫描文件...")

        def process_file(path):
            try:
                # 获取文件的MD5
                md5_hex = get_file_md5_hex(path)

                if check_md5_hex(md5_hex):
                    logger.info(f"[加载知识库]{path}内容已经存在知识库内，跳过")
                    return None

                documents: list[Document] = get_file_documents(path)

                if not documents:
                    logger.warning(f"[加载知识库]{path}内没有有效文本内容，跳过")
                    return None

                split_document: list[Document] = self.spliter.split_documents(documents)

                if not split_document:
                    logger.warning(f"[加载知识库]{path}分片后没有有效文本内容，跳过")
                    return None
                    
                return (split_document, md5_hex, path)
            except Exception as e:
                logger.error(f"[加载知识库]{path}加载失败：{str(e)}", exc_info=True)
                return None

        # 使用线程池并发处理文件读取和分片
        with ThreadPoolExecutor(max_workers=4) as executor:
            future_to_path = {executor.submit(process_file, path): path for path in allowed_files_path}
            
            for future in as_completed(future_to_path):
                processed_count += 1
                path = future_to_path[future]
                result = future.result()
                
                if result:
                    split_docs, md5, file_path = result
                    # 写入向量库（Chroma可能不是完全线程安全的，建议在主线程或加锁写入，这里简化为单线程写入）
                    try:
                        self.vector_store.add_documents(split_docs)
                        save_md5_hex(md5)
                        logger.info(f"[加载知识库]{file_path} 内容加载成功")
                        if progress_callback:
                            progress_callback(processed_count, total_files, f"已处理: {os.path.basename(file_path)}")
                    except Exception as e:
                        logger.error(f"[加载知识库]{file_path}写入向量库失败：{str(e)}", exc_info=True)
                else:
                    if progress_callback:
                        progress_callback(processed_count, total_files, f"跳过/失败: {os.path.basename(path)}")


if __name__ == '__main__':
    vs = VectorStoreService()
    # 加载知识库
    vs.load_document()
    # 获取检索器
    retriever = vs.get_retriever()
    # 测试检索器
    res = retriever.invoke("迷路")
    for r in res:
        print(r.page_content)
        print("-"*20)


