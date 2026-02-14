import os
import json
import re
from typing import List, Dict

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CLEAN_FOLDER = os.path.join(BASE_DIR, "clean_text")
CHUNKS_FOLDER = os.path.join(BASE_DIR, "structured_chunks")

os.makedirs(CHUNKS_FOLDER, exist_ok=True)

def estimate_tokens(text: str) -> int:
    """Estimate token count (rough: 1 token ≈ 4 chars for English)"""
    return len(text) // 4

def extract_sections(text: str, doc_name: str) -> List[Dict]:
    """
    Parse document into hierarchical sections based on numbering patterns.
    Handles: 1., 1.1, 2.1.2, A., (i), (a), etc.
    """
    sections = []
    
    # Split by major section headers (numbered: 1., 2., 3., or lettered: A., B., C.)
    # Pattern: start of line, number/letter + period, then whitespace and title
    section_pattern = r'^(\d+\.|[A-Z]\.)\s+(.+?)$'
    
    lines = text.split('\n')
    current_section = None
    current_content = []
    current_number = None
    
    for line in lines:
        # Check if this is a major section header
        match = re.match(section_pattern, line.strip())
        
        if match:
            # Save previous section if exists
            if current_section and current_content:
                content_text = '\n'.join(current_content).strip()
                if len(content_text) > 50:  # Only save substantial sections
                    sections.append({
                        'section': current_number,
                        'title': current_section,
                        'content': content_text,
                        'document': doc_name
                    })
            
            # Start new section
            current_number = match.group(1).strip()
            current_section = match.group(2).strip()
            current_content = []
        else:
            # Accumulate content for current section
            if line.strip():
                current_content.append(line)
    
    # Save last section
    if current_section and current_content:
        content_text = '\n'.join(current_content).strip()
        if len(content_text) > 50:
            sections.append({
                'section': current_number,
                'title': current_section,
                'content': content_text,
                'document': doc_name
            })
    
    return sections

def chunk_section(section: Dict, max_tokens: int = 500, min_tokens: int = 300) -> List[Dict]:
    """
    Split a section into chunks of 300-500 tokens while preserving meaning.
    Tries to break at paragraph or sentence boundaries.
    """
    content = section['content']
    tokens = estimate_tokens(content)
    
    # If section fits in one chunk, return as-is
    if tokens <= max_tokens:
        return [{
            'document': section['document'],
            'section': section['section'],
            'title': section['title'],
            'content': content,
            'tokens': tokens
        }]
    
    # Split into chunks
    chunks = []
    paragraphs = content.split('\n\n')
    
    current_chunk = []
    current_tokens = 0
    chunk_idx = 1
    
    for para in paragraphs:
        para_tokens = estimate_tokens(para)
        
        # If single paragraph is too large, split by sentences
        if para_tokens > max_tokens:
            # Flush current chunk first
            if current_chunk:
                chunks.append({
                    'document': section['document'],
                    'section': f"{section['section']}.{chunk_idx}",
                    'title': section['title'],
                    'content': '\n\n'.join(current_chunk).strip(),
                    'tokens': current_tokens
                })
                chunk_idx += 1
                current_chunk = []
                current_tokens = 0
            
            # Split large paragraph by sentences
            sentences = re.split(r'(?<=[.!?])\s+', para)
            for sent in sentences:
                sent_tokens = estimate_tokens(sent)
                
                if current_tokens + sent_tokens > max_tokens and current_chunk:
                    # Save current chunk
                    chunks.append({
                        'document': section['document'],
                        'section': f"{section['section']}.{chunk_idx}",
                        'title': section['title'],
                        'content': ' '.join(current_chunk).strip(),
                        'tokens': current_tokens
                    })
                    chunk_idx += 1
                    current_chunk = [sent]
                    current_tokens = sent_tokens
                else:
                    current_chunk.append(sent)
                    current_tokens += sent_tokens
        else:
            # Check if adding this paragraph exceeds max_tokens
            if current_tokens + para_tokens > max_tokens and current_chunk:
                # Save current chunk
                chunks.append({
                    'document': section['document'],
                    'section': f"{section['section']}.{chunk_idx}",
                    'title': section['title'],
                    'content': '\n\n'.join(current_chunk).strip(),
                    'tokens': current_tokens
                })
                chunk_idx += 1
                current_chunk = [para]
                current_tokens = para_tokens
            else:
                current_chunk.append(para)
                current_tokens += para_tokens
    
    # Save final chunk
    if current_chunk:
        chunks.append({
            'document': section['document'],
            'section': f"{section['section']}.{chunk_idx}" if chunk_idx > 1 else section['section'],
            'title': section['title'],
            'content': '\n\n'.join(current_chunk).strip(),
            'tokens': current_tokens
        })
    
    return chunks

def process_document(file_path: str, doc_name: str) -> List[Dict]:
    """Process a single document: extract sections and chunk them."""
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()
    
    print(f"  Parsing sections...")
    sections = extract_sections(text, doc_name)
    print(f"  Found {len(sections)} sections")
    
    print(f"  Chunking sections...")
    all_chunks = []
    for section in sections:
        section_chunks = chunk_section(section)
        all_chunks.extend(section_chunks)
    
    print(f"  Created {len(all_chunks)} chunks")
    
    # Add chunk IDs
    for idx, chunk in enumerate(all_chunks, 1):
        chunk['chunk_id'] = idx
    
    return all_chunks

def main():
    all_documents_chunks = []
    
    for file in os.listdir(CLEAN_FOLDER):
        if file.endswith('.txt'):
            print(f"\n{'='*60}")
            print(f"Processing: {file}")
            print(f"{'='*60}")
            
            file_path = os.path.join(CLEAN_FOLDER, file)
            doc_name = file.replace('.txt', '')
            
            try:
                chunks = process_document(file_path, doc_name)
                all_documents_chunks.extend(chunks)
                
                # Save individual document chunks
                output_file = os.path.join(CHUNKS_FOLDER, f"{doc_name}_chunks.json")
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(chunks, f, indent=2, ensure_ascii=False)
                
                print(f"  ✓ Saved to {os.path.basename(output_file)}")
                
                # Stats
                tokens_list = [c['tokens'] for c in chunks]
                avg_tokens = sum(tokens_list) / len(tokens_list) if tokens_list else 0
                print(f"  Avg chunk size: {avg_tokens:.0f} tokens (min: {min(tokens_list)}, max: {max(tokens_list)})")
                
            except Exception as e:
                print(f"  ✗ ERROR: {e}")
    
    # Save combined chunks for all documents
    combined_output = os.path.join(CHUNKS_FOLDER, "all_chunks.json")
    with open(combined_output, 'w', encoding='utf-8') as f:
        json.dump(all_documents_chunks, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print(f"✓ Chunking complete!")
    print(f"  Total chunks: {len(all_documents_chunks)}")
    print(f"  Output: {CHUNKS_FOLDER}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
