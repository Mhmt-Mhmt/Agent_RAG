
import sys
import os

# Add project root to sys.path
sys.path.append(os.getcwd())

from rag.vector_store import VectorStoreService
from utils.path_tool import get_abs_path
from utils.config_handler import chroma_conf

def test_rebuild_and_retrieve():
    print("Rebuilding vector store...")
    vs = VectorStoreService()
    
    # Force rebuild to ensure data is in the correct location
    vs.load_document(rebuild=True)
    
    print("\nTesting retrieval...")
    retriever = vs.get_retriever()
    
    # Try multiple queries
    queries = ["关于这个程序的作者讲一下吧", "作者是谁", "Muhammad"]
    
    for query in queries:
        print(f"\nTesting query: {query}")
        docs = retriever.invoke(query)
        print(f"Found {len(docs)} documents:")
        for i, doc in enumerate(docs):
            print(f"--- Doc {i+1} ---")
            print(f"Content: {doc.page_content}")
            print(f"Metadata: {doc.metadata}")

if __name__ == "__main__":
    test_rebuild_and_retrieve()
