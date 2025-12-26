import os
import re
import json
from pathlib import Path
from collections import defaultdict

# Biến toàn cục
GLOBAL_CONTENT_MAP = {}
GLOBAL_ELEMENTS = {}
GLOBAL_COUNTER = 1

SECTION_LEVELS = {
    "document": 0,       # Root
    "abstract": 1,
    "section": 1,
    "subsection": 2,
    "subsubsection": 3,
    "paragraph": 4,
    "subparagraph": 5
}

TEST_PAPER = ""

def get_global_elements():
    """Trả về dictionary elements hiện tại từ module"""
    global GLOBAL_ELEMENTS
    return GLOBAL_ELEMENTS

def reset_parser_state():
    """Hàm này cực kỳ quan trọng để Notebook có thể điều khiển trạng thái của module py"""
    global GLOBAL_CONTENT_MAP, GLOBAL_ELEMENTS, GLOBAL_COUNTER, TEST_PAPER
    GLOBAL_CONTENT_MAP = {}
    GLOBAL_ELEMENTS = {}
    GLOBAL_COUNTER = 1
    print("Parser state has been reset.")

def extract_document_body(full_latex):
    """
    Chỉ lấy nội dung nằm giữa \begin{document} và \end{document}.
    Loại bỏ preamble và chính tag begin/end đó.
    """
    pattern = re.compile(r'\\begin\{document\}([\s\S]*?)\\end\{document\}', re.IGNORECASE)
    match = pattern.search(full_latex)
    if match:
        return match.group(1).strip()
    # Nếu không tìm thấy, trả về nguyên bản (fallback) hoặc rỗng tùy chiến lược
    return "" 

def register_element(content):
    content = content.strip()
    
    # 1. Lọc rác: Bỏ nếu rỗng hoặc quá ngắn (dưới 2 ký tự)
    if not content or len(content) < 2:
        return None
    
    # 2. Chỉ loại bỏ nếu toàn bộ content là ký tự đặc biệt vô nghĩa (VD: ".,-", "[]", "{}")
    # Nếu có chứa chữ cái hoặc số (VD: "name", "v1.0") thì vẫn GIỮ LẠI.
    if re.match(r'^[\W_]+$', content): # \W là non-word char (không phải chữ và số)
        return None
        
    # Từ khóa cấu trúc LaTeX đứng một mình thì bỏ
    junk_keywords = {'itemize', 'enumerate', 'description', 'document', 'figure', 'table'}
    if content.lower() in junk_keywords:
        return None
    
    # Deduplication
    if content in GLOBAL_CONTENT_MAP:
        return GLOBAL_CONTENT_MAP[content]
    
    new_id = get_next_id()
    GLOBAL_CONTENT_MAP[content] = new_id
    GLOBAL_ELEMENTS[new_id] = content
    return new_id

def normalize_math_and_content(text):
    """
    Thực hiện Math Normalization theo yêu cầu 2.1.3:
    - Inline math: \(...\) -> $...$
    - Block math: $$...$$ hoặc \[...\] -> \begin{equation}...\end{equation}
    """
    # 1. Normalize Block Math: $$...$$ hoặc \[...\] -> \begin{equation}...\end{equation}
    def block_math_repl(m):
        content = m.group(1).strip()
        return f"\\begin{{equation}}{content}\\end{{equation}}"
    
    text = re.sub(r'\$\$([\s\S]*?)\$\$', block_math_repl, text)
    text = re.sub(r'\\\[([\s\S]*?)\\\]', block_math_repl, text)

    # 2. Normalize Inline Math: \(...\) -> $...$
    text = re.sub(r'\\\((.*?)\\\)', r'$\1$', text)
    
    return text

def clean_latex_commands(text):
    """
    Deep Cleaning theo yêu cầu:
    - Bỏ \centering, \label, \index, \ref...
    - Bỏ các command định dạng thừa thãi
    """
    if not text: return ""
    
    # Bỏ comment
    text = re.sub(r'(?<!\\)%.*', '', text)
    
    # Bỏ các lệnh formatting/structure không mang ngữ nghĩa nội dung
    cmds_to_remove = [
        r'\\centering', r'\\noindent', r'\\hfill', r'\\vfill', 
        r'\\newpage', r'\\clearpage', r'\\pagebreak',
        r'\\begin\{itemize\}', r'\\end\{itemize\}',
        r'\\begin\{enumerate\}', r'\\end\{enumerate\}',
        r'\\begin\{description\}', r'\\end\{description\}',
        r'\\begin\{center\}', r'\\end\{center\}',
        r'\\item', # Bỏ bullet marker
    ]
    for cmd in cmds_to_remove:
        text = re.sub(cmd, ' ', text)

    # Bỏ lệnh có tham số: \label{...}, \ref{...}, \cite{...}, \gls{...}
    # Vì Reference Extraction được làm riêng, nên trong body text ta xóa cite đi cho sạch
    text = re.sub(r'\\(label|ref|cite|eqref|gls|glspl|url|href)\{.*?\}', '', text)
    text = re.sub(r'\\(label|ref|cite|eqref|gls|glspl|url|href)\[.*?\]\{.*?\}', '', text)
    
    # Xử lý formatting text: \textbf{abc} => abc
    for _ in range(3): # Chạy vài lần cho lồng nhau
        text = re.sub(r'\\(textbf|textit|emph|texttt|textsc)\{([^{}]+)\}', r'\2', text)

    # Xử lý khoảng trắng thừa
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def split_sentences(text):
    """
    Tách câu đơn giản, bảo vệ các từ viết tắt.
    """
    if not text: return []
    
    # Mask các từ viết tắt phổ biến
    abbreviations = [
        "Fig.", "Eq.", "Tab.", "Ref.", "Sec.", "Al.", "i.e.", "e.g.", "et al.", "No.", "Vol.", "pp."
    ]
    for abbr in abbreviations:
        # Thay dấu chấm bằng token tạm <DOT>
        text = text.replace(abbr, abbr.replace('.', '<DOT>'))
    
    # Tách câu dựa trên dấu chấm/hỏi/cảm thán theo sau là khoảng trắng hoặc kết thúc
    sentences = re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?|\!)\s', text)
    
    final_sentences = []
    for s in sentences:
        # Khôi phục dấu chấm
        s = s.replace('<DOT>', '.')
        cleaned = clean_latex_commands(s)
        # Chỉ lấy câu có độ dài > 1 ký tự
        if len(cleaned) > 1:
            final_sentences.append(cleaned)
            
    return final_sentences

def get_next_id():
    global GLOBAL_COUNTER
    nid = f"id-{GLOBAL_COUNTER}"
    GLOBAL_COUNTER += 1
    return nid


def clean_latex_commands(text):
    """
    Logic mới: "Bóc vỏ" (Unwrap) thay vì "Cắt bỏ" (Remove).
    - \cite{name} -> name
    - \gls{lp} -> lp
    - {group} -> group
    """
    if not text: return ""

    # 1. Xóa Comment (%)
    text = re.sub(r'(?<!\\)%.*', '', text)

    # 2. Xóa các lệnh Metadata/Style KHÔNG CHỨA nội dung văn bản cần lấy
    # Các lệnh này xóa cả lệnh lẫn nội dung bên trong {}
    meta_commands = [
        r'\\label\{.*?\}', 
        r'\\bibliography\{.*?\}', 
        r'\\bibliographystyle\{.*?\}',
        r'\\url\{.*?\}', # URL thường không phải văn bản tự nhiên để NLP
        r'\\cref\{.*?\}', # Cross-ref thường là số (fig 1), tùy bạn muốn giữ hay bỏ. Ở đây tôi bỏ cho sạch.
        r'\\ref\{.*?\}'
    ]
    for cmd in meta_commands:
        text = re.sub(cmd, '', text)
        
    # Xóa các lệnh style đứng một mình (không có {})
    style_keywords = [
        r'\\centering', r'\\newpage', r'\\clearpage', r'\\maketitle', 
        r'\\item', r'\\noindent', r'\\hfill', r'\\vfill', r'\\small', r'\\footnotesize'
    ]
    for kw in style_keywords:
        text = re.sub(kw + r'\b', ' ', text) # Thay bằng space để không dính chữ

    # 3. UNWRAP LOOP: Bóc tách nội dung khỏi lệnh
    # Tìm pattern: \command{nội_dung} hoặc \command[opt]{nội_dung} -> thay bằng nội_dung
    # Chạy lặp để xử lý lồng nhau: \textbf{\textit{abc}} -> \textit{abc} -> abc
    
    unwrap_pattern = re.compile(r'\\[\w@]+(?:\s*\[.*?\])?\s*\{([^{}]+)\}')
    
    # Lặp tối đa 10 lần để tránh infinite loop (đủ cho hầu hết các độ sâu latex)
    for _ in range(10):
        found = False
        def replacement(m):
            nonlocal found
            found = True
            return m.group(1) # Trả về nội dung bên trong ngoặc
            
        text = unwrap_pattern.sub(replacement, text)
        if not found: # Nếu không tìm thấy lệnh nào để bóc nữa thì dừng
            break

    # 4. Xử lý tàn dư (Cleaning Leftovers)
    
    # Xử lý các dấu { } dùng để gom nhóm từ mà không có lệnh (VD: "{Some text}")
    # Xóa { và } nhưng giữ text
    text = text.replace('{', '').replace('}', '')
    
    # Xử lý các lệnh không có ngoặc nhọn còn sót lại (VD: \LaTeX, \copyright)
    # Nếu sau \ là chữ cái -> xóa \ giữ chữ (VD: \aa -> aa) hoặc xóa cả tùy logic.
    text = text.replace('\\', '')
    
    # Xóa các ký tự cú pháp latex vụn vặt
    text = text.replace('[', '').replace(']', '')
    text = text.replace('~', ' ') # Non-breaking space -> space
    text = text.replace('``', '"').replace("''", '"') # Quote latex -> Quote thường
    
    # 5. Normalize khoảng trắng
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_document_body(full_latex):
    match = re.search(r'\\begin\{document\}([\s\S]*?)\\end\{document\}', full_latex)
    if not match: return ""
    content = match.group(1)

    # Tìm điểm bắt đầu nội dung chính xác hơn
    # Ưu tiên Abstract -> Introduction -> Section -> Maketitle
    markers = [r'\\begin\{abstract\}', r'\\section', r'\\chapter', r'\\maketitle']
    first_pos = len(content)
    
    for m in markers:
        found = re.search(m, content)
        if found and found.start() < first_pos:
            first_pos = found.start()
            
    # Nếu không tìm thấy marker nào, lấy toàn bộ (tránh cắt nhầm nếu bài ngắn)
    if first_pos == len(content):
        return content
        
    return content[first_pos:]

def parse_bib_file(path: Path):
    """
    Parse file .bib thủ công bằng cách xử lý chuỗi và cân bằng ngoặc nhọn.
    """
    text = path.read_text(encoding="utf8", errors="ignore")
    entries = {}
    # Tách các entry bắt đầu bằng @ (ví dụ: @article, @inproceedings)
    raw_entries = re.split(r"@(?=[A-Za-z]+)", text)[1:]

    for entry in raw_entries:
        entry = entry.strip()
        if not entry or "{" not in entry: continue
        
        try:
            # Tách loại entry (head) và phần nội dung (body)
            entry_type, rest = entry.split("{", 1)
            entry_type = entry_type.strip().lower()
            
            # Tách citation_key (phần trước dấu phẩy đầu tiên)
            if "," not in rest: continue
            key, content = rest.split(",", 1)
            key = key.strip()

            fields = {"entry_type": entry_type}
            
            # Logic parse từng trường (field = {value})
            # Sử dụng brace_count để xử lý các ngoặc nhọn lồng nhau trong LaTeX
            field = None; buffer = ""; brace_count = 0
            
            for line in content.splitlines():
                line = line.strip()
                if not line: continue
                
                # Nếu đang ở ngoài và gặp dấu '=', nghĩa là bắt đầu một trường mới
                if "=" in line and brace_count == 0:
                    if field: fields[field] = clean_latex_commands(buffer.strip().rstrip(","))
                    
                    parts = line.split("=", 1)
                    field = parts[0].strip().lower()
                    buffer = parts[1].strip()
                    brace_count = buffer.count("{") - buffer.count("}")
                else:
                    # Nếu đang dở dang, cộng dồn vào buffer và đếm ngoặc
                    buffer += " " + line
                    brace_count += line.count("{") - line.count("}")

                # Nếu ngoặc đã cân bằng, kết thúc trường đó
                if brace_count == 0 and field:
                    val = buffer.strip().rstrip(",")
                    # Loại bỏ dấu ngoặc bao quanh giá trị
                    if val.startswith("{") and val.endswith("}"): val = val[1:-1]
                    if val.startswith('"') and val.endswith('"'): val = val[1:-1]
                    
                    fields[field] = clean_latex_commands(val)
                    field = None; buffer = ""
            
            entries[key] = fields
        except Exception:
            continue # Bỏ qua các entry lỗi định dạng
            
    return entries

def parse_single_version_hierarchy(tex_content):
    # 1. Scope
    body_content = extract_document_body(tex_content)
    if not body_content: return {}
    
    # 2. Normalize Math (giữ nguyên công thức)
    body_content = normalize_math_and_content(body_content)
    
    block_map = {}
    block_cnt = 0
    def mask_block(m):
        nonlocal block_cnt
        token = f"__BLOCK_{block_cnt}__"
        block_map[token] = m.group(0) 
        block_cnt += 1
        return f" {token} "

    env_pattern = r'\\begin\{(equation|align|figure|table|algorithm|displaymath)\*?\}([\s\S]*?)\\end\{\1\*?\}'
    body_content = re.sub(env_pattern, mask_block, body_content)
    
    # 3. Split Headers
    header_pattern = r'(\\(?:(?:sub)*section|paragraph|subparagraph)\*?\{[^}]+\}|\\begin\{abstract\})'
    parts = re.split(header_pattern, body_content)
    
    # 4. Build Tree
    root_id = register_element("DOCUMENT_ROOT") 
    parent_stack = [(0, root_id)] 
    local_hierarchy = {} 
    
    skip_section = False

    for part in parts:
        part = part.strip()
        if not part: continue
        
        h_match = re.match(r'\\((?:sub)*section|paragraph|subparagraph)\*?\{([^}]+)\}', part)
        abs_match = re.match(r'\\begin\{abstract\}', part)
        
        if h_match or abs_match:
            if abs_match:
                level, title = 1, "Abstract"
            else:
                cmd = h_match.group(1)
                title = clean_latex_commands(h_match.group(2)) # Clean title
                level = SECTION_LEVELS.get(cmd, 10)
            
            if any(x in title.lower() for x in ["reference", "bibliography"]):
                skip_section = True; continue
            else:
                skip_section = False

            while len(parent_stack) > 1 and parent_stack[-1][0] >= level:
                parent_stack.pop()
            
            p_id = parent_stack[-1][1]
            el_id = register_element(title)
            if el_id:
                local_hierarchy[el_id] = p_id
                parent_stack.append((level, el_id))
        else:
            if skip_section: continue
            p_id = parent_stack[-1][1]
            
            # Tách câu: Logic tách câu cũng cần đảm bảo không cắt vào giữa {}
            sentences = split_sentences(part)
            
            for sent in sentences:
                if "__BLOCK_" in sent:
                    token = re.search(r'__BLOCK_\d+__', sent).group(0)
                    raw_block = block_map.get(token, "")
                    el_id = register_element(raw_block) # Block giữ nguyên raw
                    if el_id: local_hierarchy[el_id] = p_id
                else:
                    # Clean sâu
                    cleaned = clean_latex_commands(sent)
                    el_id = register_element(cleaned)
                    if el_id: local_hierarchy[el_id] = p_id

    return local_hierarchy



def parse_bibitem_content(raw_text):
    """Phân tích nội dung thô bên trong \bibitem."""
    data = {}
    # 1. Tìm năm (thường là 4 chữ số trong ngoặc hoặc đứng cuối)
    year_match = re.search(r'(\d{4})', raw_text)
    if year_match: data['year'] = year_match.group(1)
    
    # 2. Tìm tiêu đề (thường nằm trong dấu ngoặc kép ``...'' hoặc \textit{...})
    title_match = re.search(r'(?:``|")([^"\'`]+)(?:\'\'|")', raw_text)
    if not title_match: title_match = re.search(r'\\textit\{([^}]+)\}', raw_text)
    if title_match: data['title'] = title_match.group(1).strip()
    
    # 3. Tìm tác giả (phần đầu tiên của bibitem trước tiêu đề hoặc năm)
    author_part = re.split(r'(?:``|"|\\textit|\\emph|\d{4})', raw_text)[0]
    if author_part: data['author'] = re.sub(r'\\(textbf|textit|emph|sc)\{([^}]+)\}', r'\2', author_part).strip().strip(',')
    
    return data


def merge_tex_recursive(file_path: Path, visited=None):
    """
    Gộp nội dung file tex và các file con được gọi qua \input, \include
    """
    if visited is None: visited = set()
    if file_path in visited: return ""
    visited.add(file_path)
    
    if not file_path.exists():
        return ""
    
    content = file_path.read_text(encoding='utf-8', errors='ignore')
    
    def repl(m):
        fname = m.group(1).strip()
        if not fname.endswith('.tex'): fname += '.tex'
        # Tìm file con trong cùng thư mục
        child_path = file_path.parent / fname
        return merge_tex_recursive(child_path, visited)
    
    # Regex bắt \input{...} hoặc \include{...}
    content = re.sub(r'\\(?:input|include)\{([^}]+)\}', repl, content)
    return content

def find_and_parse_bib_files(merged_text, base_dir):
    """
    Tìm lệnh bibliography và quét tìm file .bib tương ứng trong toàn bộ thư mục version.
    Sử dụng rglob để tìm bất kể file nằm ở root hay trong sub-folder.
    """
    bib_data = {}
    
    # Regex bắt lệnh bibliography (hỗ trợ cả \bibliography và \addbibresource)
    matches = re.findall(r'\\(?:bibliography|addbibresource)\{([^}]+)\}', merged_text)
    
    for m in matches:
        # Một lệnh có thể chứa nhiều file cách nhau dấu phẩy
        filenames = [f.strip() for f in m.split(',')]
        
        for fname in filenames:
            # 1. Chuẩn hóa tên file (bỏ đuôi .bib nếu có để thống nhất việc tìm kiếm)
            if fname.lower().endswith('.bib'):
                simple_name = fname
            else:
                simple_name = fname + ".bib"
            
            # Lấy tên file gốc (bỏ qua đường dẫn ../ hoặc content/ nếu tác giả viết thế)
            simple_name = Path(simple_name).name
            
            # 2. CHIẾN LƯỢC TÌM KIẾM (Quét toàn bộ thư mục version)
            found_path = None
            
            # Dùng rglob để tìm file có tên đó ở BẤT KỲ ĐÂU trong base_dir
            candidates = list(base_dir.rglob(simple_name))
            
            if candidates:
                # Lấy file đầu tiên tìm được (thường là file đúng nhất)
                found_path = candidates[0]
            
            # 3. Parse nếu tìm thấy
            if found_path:
                # print(f"    + Found Bib file: {found_path.relative_to(base_dir)}")
                data = parse_bib_file(found_path) 
                bib_data.update(data)
            else:
                print(f"    ! Warning: Bib file '{simple_name}' referenced in tex but not found in folder.")
                
    return bib_data

def extract_references_pipeline(tex_dir, merged_text, paper_id):
    final_refs = {}
    
    # 1. Tìm và parse dữ liệu từ các file .bib được đính trong merged_text
    external_bib_data = find_and_parse_bib_files(merged_text, tex_dir)
    has_bib = bool(external_bib_data)
    
    # 2. Tìm file main.bbl (Bắt buộc phải tên là 'main.bbl')
    # Sử dụng rglob để tìm main.bbl ở bất kỳ thư mục con nào
    bbl_candidates = list(tex_dir.rglob("main.bbl"))
    main_bbl_path = bbl_candidates[0] if bbl_candidates else None
    has_bbl = bool(main_bbl_path)
    
    # --- TRƯỜNG HỢP 1: CÓ CẢ MAIN.BBL VÀ KHO DỮ LIỆU .BIB ---
    if has_bbl and has_bib:
        # print("Case 1: Found main.bbl AND .bib data. Matching...")
        bbl_content = main_bbl_path.read_text(encoding="utf-8", errors="ignore")
        
        # Quét các bibitem trong main.bbl để lấy citation_key
        bib_matches = re.finditer(r'\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}([\s\S]*?)(?=\\bibitem|\\end\{thebibliography\}|$)', bbl_content)
        
        for idx, match in enumerate(bib_matches, 1):
            key = match.group(1).strip()
            ref_id = f"{paper_id}-bib-{idx}"
            
            # Logic: Lấy key từ bbl, sau đó đối chiếu (match) vào kho bib
            if key in external_bib_data:
                entry = external_bib_data[key]
                final_refs[ref_id] = {
                    "citation_key": key,
                    "entry_type": entry.get('entry_type', 'article'),
                    "author": entry.get('author', 'Unknown'),
                    "title": entry.get('title', 'Unknown Title'),
                    "year": entry.get('year', 'N/A'),
                    "source": "main_bbl_matched_bib"
                }
            else:
                # Fallback: Nếu key có trong bbl nhưng không tìm thấy trong bib
                # Vẫn nên parse raw để không bị mất dữ liệu tham khảo này
                raw_info = re.sub(r'\s+', ' ', match.group(2).strip())
                parsed = parse_bibitem_content(raw_info)
                final_refs[ref_id] = {
                    "citation_key": key,
                    "entry_type": "article",
                    "author": parsed.get('author', 'Unknown'),
                    "title": parsed.get('title', 'Unknown Title'),
                    "year": parsed.get('year', 'N/A'),
                    "source": "main_bbl_fallback_raw" # Đánh dấu là fallback
                }

    # --- TRƯỜNG HỢP 2: CÓ MAIN.BBL NHƯNG KHÔNG CÓ .BIB (hoặc bib rỗng) ---
    elif has_bbl and not has_bib:
        # print("Case 2: Found main.bbl but NO .bib data. Handling on raw bibitems...")
        bbl_content = main_bbl_path.read_text(encoding="utf-8", errors="ignore")
        bib_matches = re.finditer(r'\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}([\s\S]*?)(?=\\bibitem|\\end\{thebibliography\}|$)', bbl_content)
        
        for idx, match in enumerate(bib_matches, 1):
            key = match.group(1).strip()
            raw_info = re.sub(r'\s+', ' ', match.group(2).strip())
            
            # Xử lý hoàn toàn trên raw text của bibitem
            parsed = parse_bibitem_content(raw_info)
            
            ref_id = f"{paper_id}-bib-{idx}"
            final_refs[ref_id] = {
                "citation_key": key,
                "entry_type": "article",
                "author": parsed.get('author', 'Unknown'),
                "title": parsed.get('title', 'Unknown Title'),
                "year": parsed.get('year', 'N/A'),
                "source": "main_bbl_only_raw"
            }

    # --- TRƯỜNG HỢP 3: KHÔNG CÓ MAIN.BBL NHƯNG CÓ .BIB ---
    elif not has_bbl and has_bib:
        # print("Case 3: Missing main.bbl. Fallback to scanning citations + .bib lookup...")
        # Quét toàn bộ merged_text để tìm các lệnh \cite{...}
        clean_text = re.sub(r'(?<!\\)%.*', '', merged_text)
        citation_keys = set()
        
        # Regex bắt các loại cite: \cite{k}, \citep{k1,k2}, \shortcite{k}
        cite_matches = re.findall(r'\\cite\w*(?:\[.*?\])?\{([^}]+)\}', clean_text)
        
        for m in cite_matches:
            keys = [k.strip() for k in m.split(',')]
            for k in keys:
                if k: citation_keys.add(k)
        
        # Match các key tìm được với kho dữ liệu
        idx = 1
        for key in citation_keys:
            if key in external_bib_data:
                entry = external_bib_data[key]
                ref_id = f"{paper_id}-bib-{idx}"
                final_refs[ref_id] = {
                    "citation_key": key,
                    "entry_type": entry.get('entry_type', 'article'),
                    "author": entry.get('author', 'Unknown'),
                    "title": entry.get('title', 'Unknown Title'),
                    "year": entry.get('year', 'N/A'),
                    "source": "cite_scan_bib_lookup"
                }
                idx += 1

    # --- TRƯỜNG HỢP 4: KHÔNG CÓ CẢ HAI ---
    else:
        return {}
            
    return final_refs