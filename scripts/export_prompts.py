import os
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# CONFIGURATION
# ---------------------------------------------------------
# 1. Where the subskills live
SUBSKILLS_DIRECTORY = "src/prompts/subskills"

# 2. Where the high-level canonical node prompts live
CANONICAL_PROMPTS_DIRECTORY = "src/prompts/canonical_nodes"

# 3. Output folder
OUTPUT_DIRECTORY = "docs"

# 4. Valid file types
TARGET_EXTENSIONS = (".md")
# ---------------------------------------------------------

def force_white_background(paragraph):
    """
    Directly modifies the XML of the paragraph to force a 
    white background (no shading).
    """
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), 'auto') # 'auto' usually means white/transparent
    p_pr = paragraph._p.get_or_add_pPr()
    p_pr.append(shd)

def add_file_to_doc(doc, file_path, header_title):
    """Reads a file and adds it to the Word document."""
    
    # 1. Header
    header = doc.add_heading(header_title, level=1)
    header.style.font.color.rgb = RGBColor(46, 117, 182) # Blue color
    
    # 2. File Content
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        p = doc.add_paragraph(content)
        
        # Font settings (Code style)
        p.style.font.name = 'Courier New'
        p.style.font.size = Pt(9.5)
        p.style.font.color.rgb = RGBColor(0, 0, 0) 
        p.paragraph_format.left_indent = Inches(0.2)
        
        # FIX BLACK BACKGROUND
        force_white_background(p)
        
    except Exception as e:
        doc.add_paragraph(f"⚠️ Error reading file: {e}")

    # 3. Page Break to separate this file from the next
    doc.add_page_break()

def create_doc_for_node(node_name, node_path, parent_category):
    doc = Document()
    
    # --- TITLE PAGE ---
    doc.add_heading(f"Node: {node_name.upper()}", 0)
    doc.add_paragraph(f"Category: {parent_category.upper()}")
    doc.add_page_break()
    
    files_processed = 0

    # --- PART 1: ADD THE HIGH-LEVEL CANONICAL PROMPT ---
    # Look for a file named "node_name.md" inside src/prompts/canonical_nodes/
    main_prompt_found = False
    
    for ext in TARGET_EXTENSIONS:
        main_prompt_filename = f"{node_name}{ext}"
        main_prompt_path = os.path.join(CANONICAL_PROMPTS_DIRECTORY, main_prompt_filename)
        
        if os.path.exists(main_prompt_path):
            print(f"    + Found Main Prompt: {main_prompt_filename}")
            add_file_to_doc(doc, main_prompt_path, f"MAIN PROMPT: {main_prompt_filename}")
            files_processed += 1
            main_prompt_found = True
            break
    
    if not main_prompt_found:
        print(f"    - Note: No high-level prompt found in {CANONICAL_PROMPTS_DIRECTORY}")

    # --- PART 2: ADD THE SUBSKILLS ---
    # Walk through the subskills folder
    for root, _, files in os.walk(node_path):
        files.sort()
        for file in files:
            if file.endswith(TARGET_EXTENSIONS):
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, start=node_path)
                
                # Add "SUBSKILL: " prefix to distinguish from the main prompt
                add_file_to_doc(doc, full_path, f"SUBSKILL: {rel_path}")
                files_processed += 1
    
    return doc, files_processed

def main():
    if not os.path.exists(SUBSKILLS_DIRECTORY):
        print(f"❌ Error: Subskills directory '{SUBSKILLS_DIRECTORY}' not found.")
        print("   Make sure you are running this from the project root (DRG folder).")
        return

    print(f"📂 Scanning: {SUBSKILLS_DIRECTORY}")
    os.makedirs(OUTPUT_DIRECTORY, exist_ok=True)

    # Level 1: Categories (crs, pdms, rds)
    for category in os.listdir(SUBSKILLS_DIRECTORY):
        category_path = os.path.join(SUBSKILLS_DIRECTORY, category)
        
        if os.path.isdir(category_path) and not category.startswith("__"):
            
            # Level 2: Canonical Nodes (ctx_critique, etc.)
            for node in os.listdir(category_path):
                node_path = os.path.join(category_path, node)
                
                if os.path.isdir(node_path) and not node.startswith("__"):
                    print(f"   Processing: {node}...")
                    
                    doc, count = create_doc_for_node(node, node_path, category)
                    
                    if count > 0:
                        output_filename = os.path.join(OUTPUT_DIRECTORY, f"{node}.docx")
                        doc.save(output_filename)
                        print(f"     ✅ Saved ({count} items) -> {output_filename}")

    print(f"\n✨ Done! Files are in: '{OUTPUT_DIRECTORY}'")

if __name__ == "__main__":
    main()