import os
import json
import gspread
from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime

# --- NOVA LÓGICA DE AUTENTICAÇÃO ---
# O os.getenv procura por uma variável de ambiente escondida no servidor da nuvem
credenciais_nuvem = os.getenv("GOOGLE_CREDENTIALS_JSON")

if credenciais_nuvem:
    # Se achou a variável (estamos no Render!), ele transforma o texto em dicionário
    credenciais_dict = json.loads(credenciais_nuvem)
    gc = gspread.service_account_from_dict(credenciais_dict)
    print("☁️ Rodando na Nuvem!")
else:
    # Se não achou (estamos no seu computador local), ele usa o arquivo de sempre
    gc = gspread.service_account(filename='credenciais.json')
    print("💻 Rodando Localmente!")

planilha = gc.open('controle-gastos-app') 
aba = planilha.sheet1

app = FastAPI()

class Gasto(BaseModel):
    categoria: str
    valor: float

@app.post("/adicionar-gasto")
async def receber_gasto(gasto: Gasto):

    mes_atual = datetime.now().strftime("%m/%Y")

    categoria_limpa = gasto.categoria.lower().strip()

    lista_categorias = aba.col_values(1)
    cabecalho = aba.row_values(1)
    coluna_alvo = 0

    if len(cabecalho) == 0:
        aba.update_cell(1,1,"Categoria")
        cabecalho = ["Categorias"]
        lista_categorias = ["Categorias"]


    if(mes_atual in cabecalho):
        indice = cabecalho.index(mes_atual) + 1
        coluna_alvo = indice
    
    else:
        coluna_alvo = len(cabecalho) + 1
        aba.update_cell(1, coluna_alvo, mes_atual)

        
    if(categoria_limpa in lista_categorias):
        indice = lista_categorias.index(categoria_limpa) + 1
        valor_celula = aba.cell(indice, coluna_alvo).value
        valor_antigo = float(valor_celula) if valor_celula else 0.0
        novo_valor = valor_antigo + gasto.valor
        aba.update_cell(indice, coluna_alvo,novo_valor)
    
    else:    
        nova_linha = len(lista_categorias) + 1
        aba.update_cell(nova_linha, 1, categoria_limpa)
        aba.update_cell(nova_linha, coluna_alvo, gasto.valor)
   
    print(f"✅ Processando: {gasto.categoria} | R$ {gasto.valor}")
    
    return {"status": "sucesso", "mensagem": "Linha adicionada no Google Sheets!"}