"""
NFe/NFCe XML Viewer & Converter (Windows, offline)

Requisitos:
 - Python 3.8+
 - pip install lxml reportlab

Funcionalidades:
 - Abrir arquivos XML de NFe/NFCe
 - Visualizar XML bruto
 - Mostrar resumo (emitente, destinatário, itens, total)
 - Exportar para HTML (abre no navegador) e para PDF (gera arquivo e abre com o visualizador padrão)
 - Simples, offline, sem chamadas externas

Observações:
 - O XML da NFe tem estrutura padronizada, mas nem todos os arquivos seguem exatamente os mesmos namespaces.
 - Este script tenta detectar tags comuns; adapte os caminhos XPath conforme a necessidade.

"""

import os
import sys
import tempfile
import webbrowser
import tkinter as tk

import xml.etree.ElementTree as ET
from tkinter import ttk, filedialog, messagebox



try:
    from lxml import etree as LET
    XML_PARSER = 'lxml'
except Exception:
    import xml.etree.ElementTree as ET
    LET = None
    XML_PARSER = 'etree'

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm


APP_TITLE = 'NFe / NFCe Viewer & Converter (offline)'


def parse_xml(path):
    """Parse XML with lxml if available, else ElementTree. Returns root element and a helper to run XPath-like queries."""
    with open(path, 'rb') as f:
        data = f.read()

    if XML_PARSER == 'lxml':
        root = LET.fromstring(data)

        def findall(xpath_expr):
            try:
                return root.xpath(xpath_expr, namespaces=root.nsmap)
            except Exception:
                return root.findall(xpath_expr)

        def find(xpath_expr):
            res = findall(xpath_expr)
            return res[0] if res else None

        return root, find, findall
    else:
        root = ET.fromstring(data)

        def findall(xpath_expr):
            # xml.etree supports a subset of XPath; users may need to adjust queries
            try:
                return root.findall(xpath_expr)
            except Exception:
                return []

        def find(xpath_expr):
            res = findall(xpath_expr)
            return res[0] if res else None

        return root, find, findall




def pretty_xml_string(root):
    if XML_PARSER == 'lxml':
        return LET.tostring(root, pretty_print=True, encoding='utf-8').decode('utf-8')
    else:
        from xml.dom import minidom
        s = ET.tostring(root, encoding='utf-8')
        return minidom.parseString(s).toprettyxml()


def extract_summary(root, find, findall):
    """Try to get basic fields from NFe/NFCe XML. Returns a dict."""
    ns = None
    try:
        ns = getattr(root, 'nsmap', None)
    except Exception:
        ns = None

    # try common paths with and without namespace
    def txt(elem):
        return elem.text.strip() if elem is not None and elem.text else ''

    # access infNFe or infNFeSupl
    inf = find('.//infNFe') or find('.//{*}infNFe') or find('.//infNFeSupl') or find('.//{*}infNFeSupl')

    # ide
    ide = find('.//ide') or find('.//{*}ide')
    natop = txt(find('.//natOp') or find('.//{*}natOp'))
    serie = txt(find('.//serie') or find('.//{*}serie') )
    nNF = txt(find('.//nNF') or find('.//{*}nNF'))

    # emit
    emit = find('.//emit') or find('.//{*}emit')
    emit_xNome = txt(find('.//emit//xNome') or find('.//{*}emit//{*}xNome') or (emit.find('xNome') if emit is not None else None))
    emit_CNPJ = txt(find('.//emit//CNPJ') or find('.//{*}emit//{*}CNPJ') or (emit.find('CNPJ') if emit is not None else None))

    # dest
    dest = find('.//dest') or find('.//{*}dest')
    dest_xNome = txt(find('.//dest//xNome') or find('.//{*}dest//{*}xNome') or (dest.find('xNome') if dest is not None else None))
    dest_CPF = txt(find('.//dest//CPF') or find('.//{*}dest//{*}CPF') or (dest.find('CPF') if dest is not None else None))

    # total
    vProd = txt(find('.//vProd') or find('.//{*}vProd'))
    vNF = txt(find('.//vNF') or find('.//{*}vNF'))

    # items
    items = []
    dets = findall('.//det') or findall('.//{*}det')
    for d in dets:
        if XML_PARSER == 'lxml':
            prod = d.xpath('.//prod')[0] if d.xpath('.//prod') else None
            xNome = prod.xpath('.//xNome')[0].text if prod is not None and prod.xpath('.//xNome') else ''
            q = prod.xpath('.//qCom')[0].text if prod is not None and prod.xpath('.//qCom') else ''
            v = prod.xpath('.//vProd')[0].text if prod is not None and prod.xpath('.//vProd') else ''
        else:
            prod = d.find('prod')
            xNome = prod.find('xNome').text if prod is not None and prod.find('xNome') is not None else ''
            q = prod.find('qCom').text if prod is not None and prod.find('qCom') is not None else ''
            v = prod.find('vProd').text if prod is not None and prod.find('vProd') is not None else ''
        items.append({'nome': xNome, 'quant': q, 'valor': v})

    summary = {
        'natOp': natop,
        'serie': serie,
        'nNF': nNF,
        'emit_nome': emit_xNome,
        'emit_cnpj': emit_CNPJ,
        'dest_nome': dest_xNome,
        'dest_id': dest_CPF,
        'vProd': vProd,
        'vNF': vNF,
        'items': items,
    }
    return summary


def export_to_html(summary, pretty_xml, out_path):
    html = []
    html.append('<!doctype html>')
    html.append('<html lang="pt-BR">')
    html.append('<head><meta charset="utf-8"><title>NFe / NFCe - Visualização</title>')
    html.append('<style>body{font-family:Arial, Helvetica, sans-serif;margin:20px}h1{font-size:18px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:6px}</style>')
    html.append('</head><body>')
    html.append('<h1>Resumo - NFe / NFCe</h1>')
    html.append('<table>')
    rows = [
        ('Natureza da Operação', summary.get('natOp','')),
        ('Série', summary.get('serie','')),
        ('Número NF', summary.get('nNF','')),
        ('Emitente', summary.get('emit_nome','') + ' (' + summary.get('emit_cnpj','') + ')'),
        ('Destinatário', summary.get('dest_nome','') + ' (' + summary.get('dest_id','') + ')'),
        ('Valor Produtos', summary.get('vProd','')),
        ('Valor NF', summary.get('vNF','')),
    ]
    for k,v in rows:
        html.append(f'<tr><th style="text-align:left">{k}</th><td>{v}</td></tr>')
    html.append('</table>')
    html.append('<h2>Itens</h2>')
    html.append('<table><tr><th>Produto</th><th>Quantidade</th><th>Valor</th></tr>')
    for it in summary.get('items',[]):
        html.append(f'<tr><td>{it.get("nome","")}</td><td>{it.get("quant","")}</td><td>{it.get("valor","")}</td></tr>')
    html.append('</table>')
    html.append('<h2>XML (formatado)</h2>')
    html.append('<pre style="white-space:pre-wrap;word-wrap:break-word;background:#f8f8f8;padding:10px;border:1px solid #eee">')
    html.append(escape_html(pretty_xml))
    html.append('</pre>')
    html.append('</body></html>')

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(html))


def escape_html(s):
    return (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def export_to_pdf(summary, pretty_xml, out_path):
    c = canvas.Canvas(out_path, pagesize=A4)
    width, height = A4
    margin = 15 * mm
    x = margin
    y = height - margin

    def draw_line(text, newline=True, size=10):
        nonlocal y
        c.setFont('Helvetica', size)
        lines = text.split('\n')
        for line in lines:
            if y < margin + 30 * mm:
                c.showPage()
                y = height - margin
                c.setFont('Helvetica', size)
            c.drawString(x, y, line)
            y -= 12 if size == 10 else (size + 4)
        if newline:
            y -= 4

    draw_line('Resumo - NFe / NFCe', size=14)
    draw_line(f"Natureza: {summary.get('natOp','')}")
    draw_line(f"Serie: {summary.get('serie','')}  - Nº: {summary.get('nNF','')}")
    draw_line(f"Emitente: {summary.get('emit_nome','')} ({summary.get('emit_cnpj','')})")
    draw_line(f"Destinatário: {summary.get('dest_nome','')} ({summary.get('dest_id','')})")
    draw_line(f"Valor Produtos: {summary.get('vProd','')}   Valor NF: {summary.get('vNF','')}")
    draw_line('\nItens:')
    for it in summary.get('items',[]):
        draw_line(f"- {it.get('nome','')} | q: {it.get('quant','')} | v: {it.get('valor','')}")

    draw_line('\nXML formatado (trecho):')
    # put a snippet of XML only (avoid flooding the PDF). If you want full XML, remove slicing.
    xml_lines = pretty_xml.splitlines()
    snippet = '\n'.join(xml_lines[:200])
    draw_line(snippet, newline=True, size=8)

    c.save()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.minsize(900, 600)

        self.create_widgets()
        self.current_xml_path = None
        self.current_root = None
        self.current_find = None
        self.current_findall = None

    def create_widgets(self):
        frm = ttk.Frame(self)
        frm.pack(fill='both', expand=True, padx=8, pady=8)

        top = ttk.Frame(frm)
        top.pack(fill='x')

        btn_open = ttk.Button(top, text='Abrir XML', command=self.open_xml)
        btn_open.pack(side='left')

        btn_export_html = ttk.Button(top, text='Exportar HTML', command=self.export_html)
        btn_export_html.pack(side='left', padx=6)

        btn_export_pdf = ttk.Button(top, text='Exportar PDF', command=self.export_pdf)
        btn_export_pdf.pack(side='left', padx=6)

        btn_print = ttk.Button(top, text='Imprimir (abrir PDF)', command=self.print_pdf)
        btn_print.pack(side='left', padx=6)

        # splitter: left -> tree/summary, right -> raw XML
        paned = ttk.Panedwindow(frm, orient='horizontal')
        paned.pack(fill='both', expand=True, pady=8)

        left = ttk.Frame(paned, width=400)
        right = ttk.Frame(paned)
        paned.add(left, weight=1)
        paned.add(right, weight=2)

        # left: summary tree
        lbl = ttk.Label(left, text='Resumo')
        lbl.pack(anchor='w')

        cols = ('campo', 'valor')
        self.tree = ttk.Treeview(left, columns=cols, show='headings')
        self.tree.heading('campo', text='Campo')
        self.tree.heading('valor', text='Valor')
        self.tree.column('campo', width=160)
        self.tree.pack(fill='both', expand=True)

        # items
        lbl_items = ttk.Label(left, text='Itens')
        lbl_items.pack(anchor='w', pady=(8,0))
        self.items_tree = ttk.Treeview(left, columns=('produto','quant','valor'), show='headings', height=8)
        for c,h in [('produto','Produto'),('quant','Qtd'),('valor','Valor')]:
            self.items_tree.heading(c, text=h)
            self.items_tree.column(c, width=120)
        self.items_tree.pack(fill='both', expand=False)

        # right: raw xml
        lbl2 = ttk.Label(right, text='XML (formatado)')
        lbl2.pack(anchor='w')
        self.txt = tk.Text(right, wrap='none')
        self.txt.pack(fill='both', expand=True)

    def open_xml(self):
        path = filedialog.askopenfilename(title='Abrir XML', filetypes=[('XML files','*.xml'),('All files','*.*')])
        if not path:
            return
        try:
            root, find, findall = parse_xml(path)
            pretty = pretty_xml_string(root)
            summary = extract_summary(root, find, findall)

            # update UI
            self.current_xml_path = path
            self.current_root = root
            self.current_find = find
            self.current_findall = findall

            self.txt.delete('1.0', 'end')
            self.txt.insert('1.0', pretty)

            # fill summary tree
            for i in self.tree.get_children():
                self.tree.delete(i)
            rows = [
                ('Natureza', summary.get('natOp','')),
                ('Série', summary.get('serie','')),
                ('Número NF', summary.get('nNF','')),
                ('Emitente', summary.get('emit_nome','')),
                ('Emitente CNPJ', summary.get('emit_cnpj','')),
                ('Destinatário', summary.get('dest_nome','')),
                ('Dest ID (CPF/CNPJ)', summary.get('dest_id','')),
                ('Valor Produtos', summary.get('vProd','')),
                ('Valor NF', summary.get('vNF','')),
            ]
            for k,v in rows:
                self.tree.insert('', 'end', values=(k, v))

            for i in self.items_tree.get_children():
                self.items_tree.delete(i)
            for it in summary.get('items',[]):
                self.items_tree.insert('', 'end', values=(it.get('nome',''), it.get('quant',''), it.get('valor','')))

            messagebox.showinfo('OK', f'XML carregado: {os.path.basename(path)}')
        except Exception as e:
            messagebox.showerror('Erro', f'Falha ao abrir XML:\n{e}')

    def export_html(self):
        if not self.current_root:
            messagebox.showwarning('Aviso','Abra um arquivo XML primeiro')
            return
        pretty = self.txt.get('1.0','end')
        summary = extract_summary(self.current_root, self.current_find, self.current_findall)
        out = filedialog.asksaveasfilename(defaultextension='.html', filetypes=[('HTML','*.html')], title='Salvar HTML como')
        if not out:
            return
        try:
            export_to_html(summary, pretty, out)
            webbrowser.open('file://' + os.path.abspath(out))
        except Exception as e:
            messagebox.showerror('Erro','Falha ao exportar HTML:\n' + str(e))

    def export_pdf(self):
        if not self.current_root:
            messagebox.showwarning('Aviso','Abra um arquivo XML primeiro')
            return
        pretty = self.txt.get('1.0','end')
        summary = extract_summary(self.current_root, self.current_find, self.current_findall)
        out = filedialog.asksaveasfilename(defaultextension='.pdf', filetypes=[('PDF','*.pdf')], title='Salvar PDF como')
        if not out:
            return
        try:
            export_to_pdf(summary, pretty, out)
            messagebox.showinfo('OK', 'PDF gerado: ' + out)
        except Exception as e:
            messagebox.showerror('Erro','Falha ao exportar PDF:\n' + str(e))

    def print_pdf(self):
        # generate temp pdf and open it with default viewer (user can print from there)
        if not self.current_root:
            messagebox.showwarning('Aviso','Abra um arquivo XML primeiro')
            return
        pretty = self.txt.get('1.0','end')
        summary = extract_summary(self.current_root, self.current_find, self.current_findall)
        fd, tmp_path = tempfile.mkstemp(suffix='.pdf')
        os.close(fd)
        try:
            export_to_pdf(summary, pretty, tmp_path)
            # open on Windows with startfile, cross-platform fallback to webbrowser
            try:
                if sys.platform.startswith('win'):
                    os.startfile(tmp_path)
                else:
                    webbrowser.open('file://' + os.path.abspath(tmp_path))
            except Exception:
                webbrowser.open('file://' + os.path.abspath(tmp_path))
        except Exception as e:
            messagebox.showerror('Erro','Falha ao gerar/abrir PDF:\n' + str(e))


if __name__ == '__main__':
    # quick check for dependencies
    miss = []
    try:
        import reportlab
    except Exception:
        miss.append('reportlab')
    if LET is None:
        # lxml optional
        pass

    if miss:
        msg = 'Dependências ausentes: ' + ', '.join(miss) + '\nInstale com: pip install lxml reportlab'
        print(msg)
        messagebox.showerror('Dependências ausentes', msg)
        sys.exit(1)

    app = App()
    app.mainloop()
