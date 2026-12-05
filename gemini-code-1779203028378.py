import xml.etree.ElementTree as ET
from tabulate import tabulate


def visualizar_nfe(caminho_xml):
    try:
        # Carrega e mapeia o arquivo XML
        tree = ET.parse(caminho_xml)
        root = tree.getroot()

        # O namespace padrão da SEFAZ para NF-e
        ns = {"nfe": "http://www.portalfiscal.inf.br/nfe"}

        # 1. Informações Básicas da Nota
        ide = root.find(".//nfe:ide", ns)
        n_nf = ide.find("nfe:nNF", ns).text
        serie = ide.find("nfe:serie", ns).text
        dh_emi = ide.find("nfe:dhEmi", ns).text.split("T")[0]

        # Chave de acesso (geralmente na tag infNFe)
        inf_nfe = root.find(".//nfe:infNFe", ns)
        chave = inf_nfe.attrib["Id"].replace("NFe", "")

        print("-" * 60)
        print(f"   NOTA FISCAL ELETRÔNICA Nº {n_nf} - SÉRIE: {serie}")
        print(f"   Data de Emissão: {dh_emi}")
        print(f"   Chave de Acesso: {chave}")
        print("-" * 60)

        # 2. Dados do Emitente
        emit = root.find(".//nfe:emit", ns)
        emit_nome = emit.find("nfe:xNome", ns).text
        emit_cnpj = emit.find("nfe:CNPJ", ns).text
        print(f"EMITENTE: {emit_nome} ({emit_cnpj})")

        # 3. Dados do Destinatário
        dest = root.find(".//nfe:dest", ns)
        if dest is not None:
            dest_nome = dest.find("nfe:xNome", ns).text
            # Destinatário pode ser CPF ou CNPJ
            dest_doc = (
                dest.find("nfe:CNPJ", ns).text
                if dest.find("nfe:CNPJ", ns) is not None
                else dest.find("nfe:CPF", ns).text
            )
            print(f"DESTINATÁRIO: {dest_nome} ({dest_doc})")
        print("-" * 60)

        # 4. Itens / Produtos da Nota
        print("PRODUTOS / SERVIÇOS:")
        produtos_tabela = []

        for det in root.findall(".//nfe:det", ns):
            num_item = det.attrib["nItem"]
            prod = det.find("nfe:prod", ns)
            descricao = prod.find("nfe:xProd", ns).text
            qtd = float(prod.find("nfe:qCom", ns).text)
            v_un = float(prod.find("nfe:vUnCom", ns).text)
            v_prod = float(prod.find("nfe:vProd", ns).text)

            produtos_tabela.append(
                [num_item, descricao, f"{qtd:.2f}", f"R$ {v_un:.2f}", f"R$ {v_prod:.2f}"]
            )

        headers = ["Item", "Descrição", "Qtd", "Valor Unit.", "Total Item"]
        print(tabulate(produtos_tabela, headers=headers, tablefmt="grid"))
        print("-" * 60)

        # 5. Totais da Nota
        total = root.find(".//nfe:total/nfe:ICMSTot", ns)
        v_bc = total.find("nfe:vBC", ns).text
        v_nf = total.find("nfe:vNF", ns).text

        print(f"Base de Cálculo ICMS: R$ {float(v_bc):.2f}")
        print(f"VALOR TOTAL DA NOTA: R$ {float(v_nf):.2f}")
        print("-" * 60)

    except FileNotFoundError:
        print(f"Erro: O arquivo '{caminho_xml}' não foi encontrado.")
    except Exception as e:
        print(f"Erro ao processar a nota fiscal: {e}")


# Substitua pelo caminho do seu arquivo XML de teste
caminho_do_arquivo = "sua_nota_fiscal.xml"
visualizar_nfe(caminho_do_arquivo)