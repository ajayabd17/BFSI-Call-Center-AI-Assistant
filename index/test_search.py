import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INDEX_DIR = os.path.join(BASE_DIR, "index")

class RBISearchEngine:
    def __init__(self):
        """Initialize the RBI regulatory search engine."""
        print("Loading RBI Knowledge Base...")
        
        # Load config
        config_file = os.path.join(INDEX_DIR, "config.json")
        with open(config_file, 'r') as f:
            self.config = json.load(f)
        
        # Load FAISS index
        index_file = os.path.join(INDEX_DIR, "rbi_index.faiss")
        self.index = faiss.read_index(index_file)
        
        # Load metadata
        metadata_file = os.path.join(INDEX_DIR, "metadata.json")
        with open(metadata_file, 'r', encoding='utf-8') as f:
            self.metadata = json.load(f)
        
        # Load embedding model
        self.model = SentenceTransformer(self.config['model_name'])
        
        print(f"  ✓ Loaded {len(self.metadata)} chunks")
        print(f"  ✓ Model: {self.config['model_name']}")
        print(f"  ✓ Ready for search\n")
    
    def search(self, query, top_k=3):
        """
        Search for relevant regulatory chunks.
        
        Args:
            query: Natural language query
            top_k: Number of results to return
            
        Returns:
            List of (chunk, score) tuples
        """
        # Generate query embedding
        query_embedding = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )
        
        # Search FAISS index
        scores, indices = self.index.search(query_embedding.astype('float32'), top_k)
        
        # Retrieve metadata for results
        results = []
        for idx, score in zip(indices[0], scores[0]):
            if idx < len(self.metadata):
                chunk = self.metadata[idx]
                results.append((chunk, float(score)))
        
        return results
    
    def display_results(self, query, results):
        """Pretty print search results."""
        print(f"{'='*70}")
        print(f"QUERY: {query}")
        print(f"{'='*70}\n")
        
        for i, (chunk, score) in enumerate(results, 1):
            print(f"[{i}] Score: {score:.4f}")
            print(f"Document: {chunk['document']}")
            print(f"Section: {chunk['section']}")
            print(f"Title: {chunk['title']}")
            print(f"\nContent Preview:")
            content_preview = chunk['content'][:400] + "..." if len(chunk['content']) > 400 else chunk['content']
            print(content_preview)
            print(f"\n{'-'*70}\n")

def run_validation_tests():
    """Run critical validation queries to ensure retrieval works."""
    
    engine = RBISearchEngine()
    
    # Test queries covering key regulatory topics
    test_queries = [
        {
            "query": "Can banks lend to their directors?",
            "expected_section": "2.1.2",
            "topic": "Director Lending Restrictions"
        },
        {
            "query": "foreclosure charges prepayment penalty floating rate loans",
            "expected_doc": "RBI loan",
            "topic": "NBFC Foreclosure Rules"
        },
        {
            "query": "base rate system computation calculation",
            "expected_doc": "RBI IR",
            "topic": "Interest Rate Base Rate"
        },
        {
            "query": "fair practices code grievance redressal",
            "expected_doc": "RBI loan",
            "topic": "NBFC Fair Practices"
        },
        {
            "query": "infrastructure financing criteria eligible projects",
            "expected_doc": "RBI L&A",
            "topic": "Infrastructure Finance"
        }
    ]
    
    print("\n" + "="*70)
    print("VALIDATION TEST SUITE - RBI Regulatory Retrieval")
    print("="*70 + "\n")
    
    passed = 0
    for test in test_queries:
        print(f"\n{'█'*70}")
        print(f"TEST: {test['topic']}")
        print(f"{'█'*70}")
        
        results = engine.search(test['query'], top_k=3)
        engine.display_results(test['query'], results)
        
        # Validation check
        top_result = results[0][0]
        
        checks = []
        if 'expected_section' in test:
            matches = test['expected_section'] in top_result['section']
            checks.append(('Section Match', matches))
        
        if 'expected_doc' in test:
            matches = test['expected_doc'] in top_result['document']
            checks.append(('Document Match', matches))
        
        # Score should be high (>0.3 for normalized cosine similarity)
        score_ok = results[0][1] > 0.3
        checks.append(('High Relevance Score', score_ok))
        
        test_passed = all(check[1] for check in checks)
        
        print(f"VALIDATION:")
        for check_name, result in checks:
            status = "✓" if result else "✗"
            print(f"  {status} {check_name}")
        
        if test_passed:
            passed += 1
            print(f"\n✅ TEST PASSED")
        else:
            print(f"\n❌ TEST FAILED")
        
        print()
    
    print(f"{'='*70}")
    print(f"VALIDATION SUMMARY: {passed}/{len(test_queries)} tests passed")
    print(f"{'='*70}\n")
    
    if passed == len(test_queries):
        print("🎯 ALL TESTS PASSED - Retrieval system is working correctly!")
        print("\n✅ Ready for RAG integration")
    else:
        print("⚠️  Some tests failed - review results above")
    
    return engine

def interactive_search(engine):
    """Interactive search mode for testing."""
    print("\n" + "="*70)
    print("INTERACTIVE SEARCH MODE")
    print("="*70)
    print("Enter queries to search RBI regulatory knowledge base")
    print("Type 'quit' to exit\n")
    
    while True:
        query = input("Query: ").strip()
        if query.lower() in ['quit', 'exit', 'q']:
            break
        
        if not query:
            continue
        
        results = engine.search(query, top_k=3)
        engine.display_results(query, results)
        print()

if __name__ == "__main__":
    # Run validation tests
    engine = run_validation_tests()
    
    # Optional: Interactive mode
    try:
        interactive_search(engine)
    except KeyboardInterrupt:
        print("\n\nExiting...")
