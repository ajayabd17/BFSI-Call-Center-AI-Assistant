import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHUNKS_FILE = os.path.join(BASE_DIR, "structured_chunks", "all_chunks.json")
EMBEDDINGS_DIR = os.path.join(BASE_DIR, "embeddings")
INDEX_DIR = os.path.join(BASE_DIR, "index")

os.makedirs(EMBEDDINGS_DIR, exist_ok=True)
os.makedirs(INDEX_DIR, exist_ok=True)

def load_chunks():
    """Load all chunks from JSON."""
    print("Loading chunks...")
    with open(CHUNKS_FILE, 'r', encoding='utf-8') as f:
        chunks = json.load(f)
    print(f"  ✓ Loaded {len(chunks)} chunks")
    return chunks

def generate_embeddings(chunks, model_name='all-MiniLM-L6-v2'):
    """
    Generate embeddings for all chunks.
    Using all-MiniLM-L6-v2: Fast, 384-dim, good for semantic search.
    """
    print(f"\nLoading embedding model: {model_name}")
    model = SentenceTransformer(model_name)
    print(f"  ✓ Model loaded (embedding dim: {model.get_sentence_embedding_dimension()})")
    
    print(f"\nGenerating embeddings for {len(chunks)} chunks...")
    
    # Prepare text for embedding (combine title + content for better context)
    texts = []
    for chunk in chunks:
        # Include section context in embedding
        text = f"{chunk['title']}\n{chunk['content']}"
        texts.append(text)
    
    # Generate embeddings in batches
    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True  # Normalize for cosine similarity
    )
    
    print(f"  ✓ Generated {len(embeddings)} embeddings")
    print(f"  Shape: {embeddings.shape}")
    
    return embeddings, model.get_sentence_embedding_dimension()

def build_faiss_index(embeddings, dimension):
    """
    Build FAISS index for fast similarity search.
    Using IndexFlatIP (Inner Product) for normalized vectors = cosine similarity.
    """
    print(f"\nBuilding FAISS index...")
    
    # For small datasets (<100k), use flat index (exact search)
    # IndexFlatIP with normalized vectors = cosine similarity
    index = faiss.IndexFlatIP(dimension)
    
    # Add embeddings to index
    index.add(embeddings.astype('float32'))
    
    print(f"  ✓ Index built")
    print(f"  Total vectors: {index.ntotal}")
    print(f"  Dimension: {dimension}")
    
    return index

def save_artifacts(chunks, embeddings, index):
    """Save embeddings, index, and metadata."""
    print(f"\nSaving artifacts...")
    
    # Save embeddings
    embeddings_file = os.path.join(EMBEDDINGS_DIR, "chunk_embeddings.npy")
    np.save(embeddings_file, embeddings)
    print(f"  ✓ Embeddings saved: {embeddings_file}")
    
    # Save FAISS index
    index_file = os.path.join(INDEX_DIR, "rbi_index.faiss")
    faiss.write_index(index, index_file)
    print(f"  ✓ FAISS index saved: {index_file}")
    
    # Save metadata (for retrieving chunk details after search)
    metadata = []
    for chunk in chunks:
        metadata.append({
            'chunk_id': chunk['chunk_id'],
            'document': chunk['document'],
            'section': chunk['section'],
            'title': chunk['title'],
            'content': chunk['content'],
            'tokens': chunk['tokens']
        })
    
    metadata_file = os.path.join(INDEX_DIR, "metadata.json")
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f"  ✓ Metadata saved: {metadata_file}")
    
    # Save config
    config = {
        'model_name': 'all-MiniLM-L6-v2',
        'embedding_dimension': embeddings.shape[1],
        'total_chunks': len(chunks),
        'index_type': 'IndexFlatIP',
        'normalized': True
    }
    
    config_file = os.path.join(INDEX_DIR, "config.json")
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)
    print(f"  ✓ Config saved: {config_file}")

def main():
    print("="*60)
    print("RBI REGULATORY KNOWLEDGE BASE - EMBEDDING PIPELINE")
    print("="*60)
    
    # Load chunks
    chunks = load_chunks()
    
    # Generate embeddings
    embeddings, dimension = generate_embeddings(chunks)
    
    # Build FAISS index
    index = build_faiss_index(embeddings, dimension)
    
    # Save everything
    save_artifacts(chunks, embeddings, index)
    
    print("\n" + "="*60)
    print("✓ EMBEDDING PIPELINE COMPLETE")
    print("="*60)
    print(f"\nRBI Knowledge Base Ready:")
    print(f"  • {len(chunks)} regulatory chunks indexed")
    print(f"  • {dimension}-dimensional embeddings")
    print(f"  • Fast semantic search enabled")
    print(f"\nNext: Run test_search.py to validate retrieval")
    print("="*60)

if __name__ == "__main__":
    main()
