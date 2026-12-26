"""Fix a text file or a PDF from the command line.

    python fix.py old.pdf -o fixed.txt
    python fix.py old.txt
    python fix.py --text "jkpo;ehL muR Notice No. 14"
"""
import argparse, sys
from fontfix import FontFixer


def read(path):
    if not path.lower().endswith('.pdf'):
        return open(path, encoding='utf-8').read()
    import pypdfium2
    pdf = pypdfium2.PdfDocument(path)
    text = '\n'.join(page.get_textpage().get_text_range() for page in pdf).replace('\r\n', '\n')
    if not text.strip():
        sys.exit('This PDF has no text inside. It is probably a scan and needs OCR first.')
    return text


def main():
    ap = argparse.ArgumentParser(description='Turn old-font Tamil and Hindi text into Unicode.')
    ap.add_argument('file', nargs='?', help='a .txt file (UTF-8) or a .pdf file')
    ap.add_argument('--text', help='text to fix, instead of a file')
    ap.add_argument('-o', '--out', help='where to save the result (default: print it)')
    ap.add_argument('--model', default='tejes49/indic-old-font-fixer', help='Hugging Face model name')
    ap.add_argument('--folder', help='a local model folder, to work without the internet')
    a = ap.parse_args()
    if a.text is None and not a.file:
        ap.error('give a file or --text')
    text = a.text if a.text is not None else read(a.file)
    folder = a.folder
    if not folder:
        from huggingface_hub import snapshot_download
        folder = snapshot_download(a.model)
    fixed = FontFixer(folder).fix(text)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(fixed)
        print('Saved', a.out)
    else:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
        print(fixed)


if __name__ == '__main__':
    main()
