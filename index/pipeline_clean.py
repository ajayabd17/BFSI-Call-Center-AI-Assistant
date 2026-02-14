import os
import re

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_FOLDER = os.path.join(BASE_DIR, "raw_text")
CLEAN_FOLDER = os.path.join(BASE_DIR, "clean_text")

os.makedirs(CLEAN_FOLDER, exist_ok=True)

def clean_text(text):
    """
    Clean RBI circular text by removing noise while preserving all regulatory clauses.
    
    Removes:
    - Cover page (letterhead, circular numbers, salutation)
    - Table of contents
    - Page headers/footers
    - Annex/Appendix sections
    - OCR artifacts
    
    Preserves:
    - All substantive regulatory sections (Purpose, Classification, numbered clauses)
    """
    original_length = len(text)
    if original_length == 0:
        return ""

    # Step 1: Remove cover page elements BEFORE finding content start
    # Remove circular reference numbers (at start of lines or in headers)
    text = re.sub(r'^RBI/\d{4}-\d{2}/\d+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^DBR?\.No\.Dir\.BC\.\d+/[\d\.]+/\d{4}-\d{2}', '', text, flags=re.MULTILINE)
    text = re.sub(r'^DNBR?\s*\(PD\)\s*CC\.No\.\d+/[\d\.]+/\d{4}-\d{2}', '', text, flags=re.MULTILINE)
    
    # Remove Saka dates only (keep regulatory dates like "September 28, 2006")
    text = re.sub(r'Ashadha\s+\d+,\s+\d+\s+\(Saka\)', '', text)
    
    # Remove salutation block
    text = re.sub(r'Dear\s+Sir\s*/?\s*Madam.*?Yours\s+faithfully.*?Chief\s+General\s+Manager', '', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Remove letterhead and department info
    text = re.sub(r'Department\s+[Oo]f\s+.*?Mumbai\s*[-–]\s*\d{6}', '', text, flags=re.DOTALL)
    text = re.sub(r'Tel\s+No:.*?Email.*?@rbi\.org\.in', '', text, flags=re.DOTALL)
    text = re.sub(r'FAX\s+NO\..*?E-mail\s+address.*?@rbi\.org\.in', '', text, flags=re.DOTALL)
    
    # Remove URLs and emails
    text = re.sub(r'www\.rbi\.?org\.in', '', text)
    text = re.sub(r'https?://[^\s]+', '', text)
    text = re.sub(r'\S+@rbi\.org\.in', '', text)
    
    # Remove OCR artifacts and garbled text
    text = re.sub(r'le\s*®\s*s\s*anda\s*Rad\s*da', '', text)
    text = re.sub(r'aferor\s+fafereare\s+feroaer.*?\d{6}', '', text)  # OCR garbage with PIN codes
    text = re.sub(r'भारतीय.*?RESERVE BANK OF INDIA.*?_{5,}', '', text, flags=re.DOTALL)
    text = re.sub(r'Ǒहंदȣ\s+आसान\s+है.*?बढ़ाइए', '', text)
    text = re.sub(r'^All\s+Scheduled\s+Commercial\s+Banks.*?RRBs?\)\s*$', '', text, flags=re.MULTILINE)
    
    # Step 2: Remove Table of Contents and document structure sections
    # Strategy: Find "CONTENTS" or "Table of Contents", then find where actual regulatory
    # content starts (looks for paragraphs, not just numbered lists)
    
    toc_removed = False
    
    # Find CONTENTS/TOC section
    toc_start = None
    toc_match = re.search(r'(CONTENTS|Table\s+of\s+Contents|Structure)\s*$', text, re.MULTILINE | re.IGNORECASE)
    if toc_match:
        toc_start = toc_match.start()
    
    if toc_start is not None:
        # From TOC start, find where actual content begins
        # Look for section like "1. Introduction" or "A. Purpose" followed by a paragraph
        post_toc = text[toc_start:]
        
        # Find actual content: numbered section + paragraph (not just a line)
        content_patterns = [
            r'^1\.\s+(?:Introduction|INTRODUCTION)\s*\n(?:[A-Z]|\w{10,})',  # "1. Introduction\nThe Reserve..."
            r'^A\.\s+Purpose\s*\n\w{10,}',  # "A. Purpose\nTo consolidate..."
            r'MASTER\s+CIRCULAR\s+ON',
        ]
        
        for pattern in content_patterns:
            match = re.search(pattern, post_toc, re.MULTILINE)
            if match:
                # Found actual content - remove everything from toc_start to here
                text = text[:toc_start] + post_toc[match.start():]
                print(f"  ✓ Removed TOC/Structure section")
                toc_removed = True
                break
    
    # Fallback: If no TOC found but there are duplicate "1. Introduction" entries
    if not toc_removed:
        # Find all occurrences of "1. Introduction"
        intro_matches = list(re.finditer(r'^1\.?\s*Introduction\s*$', text, re.MULTILINE | re.IGNORECASE))
        if len(intro_matches) >= 2:
            # Use the second occurrence (first is likely TOC, second is actual content)
            text = text[intro_matches[1].start():]
            print(f"  ✓ Removed duplicate TOC entries (using 2nd occurrence)")
            toc_removed = True
        elif len(intro_matches) == 1:
            # Check if there's substantial text after this "1. Introduction"
            intro_pos = intro_matches[0].start()
            next_100_chars = text[intro_matches[0].end():intro_matches[0].end()+100]
            # If next content is mostly just more numbered items (2., 3., A., i.), it's TOC
            if re.search(r'^\s*(?:[2-9]\.|[A-Z]\.|[ivx]+\.)\s+\w+\s*$', next_100_chars, re.MULTILINE):
                # This looks like TOC, search for actual content further down
                actual_content = re.search(
                    r'^1\.\s+Introduction\s*\n.{50,}',  # "1. Introduction" followed by substantial text
                    text[intro_pos+10:], 
                    re.MULTILINE | re.DOTALL
                )
                if actual_content:
                    text = text[intro_pos+10+actual_content.start():]
                    print(f"  ✓ Removed TOC (found actual content with paragraph)")
                    toc_removed = True
    
    # Step 3: Find and extract main content start
    # After TOC removal, find the standard RBI circular structure starting points
    if not toc_removed:
        start_patterns = [
            r'MASTER\s+CIRCULAR\s+(ON|-)?\s*',
            r'^A\.\s*Purpose',
            r'^1\.\s+Introduction',
        ]
        
        start_pos = None
        for pattern in start_patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                start_pos = match.start()
                break
        
        if start_pos is not None:
            text = text[start_pos:]
        else:
            print("  ⚠️  Warning: Could not find standard content start marker")
    
    # Step 4: Remove Annex/Appendix sections (but keep main content)
    # Only match when Annex/Appendix appears as a standalone section header
    # NOT when it's part of TOC (which appears early in document)
    annex_patterns = [
        r'\n\s*Annex\s+[I\d]+\s*[:\n-]\s*[A-Z]',  # "Annex 1:\nList..." or "Annex I\nList"
        r'\n\s*Appendix\s*[:\n-]\s*List\s+of\s+circulars',  # "Appendix:\nList of circulars"
    ]
    
    # Only consider Annex matches after 10KB to avoid TOC references
    earliest_annex = None
    for pattern in annex_patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            if match.start() > 10000:  # Must be past substantial content
                if earliest_annex is None or match.start() < earliest_annex:
                    earliest_annex = match.start()
                break  # Use first valid match per pattern
    
    if earliest_annex:
        text = text[:earliest_annex]
        print(f"  ✓ Removed Annex/Appendix from position {earliest_annex:,}")
    
    # Step 5: Remove page headers/footers
    text = re.sub(r'DBR?\s*[-–]\s*MC\s+on\s+.*?\s*[-–]\s*\d{4}', '', text, flags=re.IGNORECASE)
    text = re.sub(r'DBOD\s*[-–]\s*MC\s+on\s+.*?\s*[-–]\s*\d{4}', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\n\s*Page\s*\d+\s*\n', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'\n\s*[ivxlcdm]+\s*\n', '\n', text, flags=re.IGNORECASE)  # Roman numerals
    
    # Step 6: Normalize whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)  # Max 2 consecutive newlines
    text = re.sub(r'[ \t]{2,}', ' ', text)  # Multiple spaces → single
    text = re.sub(r'[ \t]+\n', '\n', text)  # Trailing spaces
    text = re.sub(r'\n[ \t]+', '\n', text)  # Leading spaces
    
    cleaned_length = len(text)
    reduction = ((original_length - cleaned_length) / original_length * 100) if original_length > 0 else 0
    
    print(f"  {original_length:,} → {cleaned_length:,} chars ({reduction:.1f}% reduced)")
    
    if cleaned_length < 500:
        print(f"  ⚠️  Warning: Output very small ({cleaned_length} chars) - possible over-cleaning")
    elif reduction > 95:
        print(f"  ⚠️  Warning: High reduction ({reduction:.1f}%) - verify content preserved")

    return text.strip()

for file in os.listdir(RAW_FOLDER):
    if file.endswith(".txt"):
        print(f"\n{'='*60}")
        print(f"Processing: {file}")
        print(f"{'='*60}")
        
        try:
            with open(os.path.join(RAW_FOLDER, file), "r", encoding="utf-8") as f:
                raw = f.read()
            
            if len(raw) == 0:
                print(f"  ⚠️  WARNING: Input file is empty!")
                continue

            cleaned = clean_text(raw)

            with open(os.path.join(CLEAN_FOLDER, file), "w", encoding="utf-8") as f:
                f.write(cleaned)
                
        except Exception as e:
            print(f"  ❌ ERROR processing {file}: {e}")

print("Cleaning completed safely.")
