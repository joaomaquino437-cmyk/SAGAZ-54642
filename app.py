from flask import Flask, jsonify, request
import sqlite3
import requests

app = Flask(__name__)

# =========================
# CONFIG WHATSAPP (META)
# =========================
VERIFY_TOKEN = "sagaz123"
ACCESS_TOKEN = "EAAOk4e28BZA0BRwLgHwVZAT9tlgWY72ZBEy6ZCUNzjUE9JCv41uZBZAromrfFYgGSQXSAZAyUTxYKhfpW2tbo9pFTfdivOnwsY7ukhT7TIKtOZCF0nOW48n19eBveTXi3LFmDcBqObsjbuYSvzdBN6nWR4xG8lCPnNJClsGzIwtjZB0jPBx2ZARqKp7ZBkucDtxRYLiWZAXfNrSX1LrESr5ZBNwtqw0QS0Kfjh2zRdDe1aDEWbBjzbk7hQfZAslloOvF4fhjXn3CVOitnVDGzKZAwd7y2HI"
PHONE_NUMBER_ID = "1148935498307081"

GRAPH_URL = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"


# =========================
# CONEXÃO E INICIALIZAÇÃO DO BD
# =========================
def conectar_bd():
    conexao = sqlite3.connect("marketplace.db")
    conexao.row_factory = sqlite3.Row
    return conexao


def inicializar_tabelas():
    """Garante que a tabela de produtos e de estados existem no banco."""
    conexao = conectar_bd()
    cursor = conexao.cursor()

    # Tabela de produtos (igual à do teu Ficheiro 1)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        categoria TEXT NOT NULL,
        preco REAL NOT NULL,
        descricao TEXT,
        telefone TEXT NOT NULL,
        email TEXT,
        localizacao TEXT NOT NULL
    )
    """)

    # Nova tabela para o Bot lembrar em que passo da conversa o utilizador está
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS estados_utilizadores (
        numero TEXT PRIMARY KEY,
        estado TEXT NOT NULL,
        nome TEXT,
        categoria TEXT,
        preco REAL,
        descricao TEXT,
        localizacao TEXT
    )
    """)
    conexao.commit()
    conexao.close()


# Executa ao iniciar o Flask
inicializar_tabelas()


# =========================
# GESTÃO DE ESTADOS DO BOT
# =========================
def obter_estado(numero):
    conexao = conectar_bd()
    cursor = conexao.cursor()
    cursor.execute(
        "SELECT * FROM estados_utilizadores WHERE numero = ?", (numero,))
    resultado = cursor.fetchone()
    conexao.close()
    return dict(resultado) if resultado else None


def definir_estado(numero, estado, dados=None):
    conexao = conectar_bd()
    cursor = conexao.cursor()
    if dados is None:
        dados = {}

    # Insere ou atualiza o estado e os dados temporários do utilizador
    cursor.execute("""
    INSERT INTO estados_utilizadores (numero, estado, nome, categoria, preco, descricao, localizacao)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(numero) DO UPDATE SET 
        estado=excluded.estado,
        nome=COALESCE(excluded.nome, estados_utilizadores.nome),
        categoria=COALESCE(excluded.categoria, estados_utilizadores.categoria),
        preco=COALESCE(excluded.preco, estados_utilizadores.preco),
        descricao=COALESCE(excluded.descricao, estados_utilizadores.descricao),
        localizacao=COALESCE(excluded.localizacao, estados_utilizadores.localizacao)
    """, (
        numero, estado, dados.get("nome"), dados.get("categoria"),
        dados.get("preco"), dados.get("descricao"), dados.get("localizacao")
    ))
    conexao.commit()
    conexao.close()


def limpar_estado(numero):
    conexao = conectar_bd()
    cursor = conexao.cursor()
    cursor.execute(
        "DELETE FROM estados_utilizadores WHERE numero = ?", (numero,))
    conexao.commit()
    conexao.close()


# =========================
# ENVIAR MENSAGEM WHATSAPP
# =========================
def enviar_mensagem(numero, texto):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "to": numero,
        "type": "text",
        "text": {"body": texto}
    }
    requests.post(GRAPH_URL, headers=headers, json=data)


# =========================
# WEBHOOK WHATSAPP (META)
# =========================
@app.route("/whatsapp", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Erro de verificação", 403


@app.route("/whatsapp", methods=["POST"])
def webhook():
    data = request.get_json()

    try:
        entry = data["entry"][0]["changes"][0]["value"]
        if "messages" not in entry:
            return "OK", 200

        message = entry["messages"][0]
        texto = message.get("text", {}).get("body", "").strip()
        texto_lower = texto.lower()
        numero = message.get("from")

        # Se o utilizador pedir para sair ou iniciar
        if texto_lower in ["menu", "olá", "ola", "cancelar"]:
            limpar_estado(numero)
            msg_menu = "Olá 👋 Bem-vindo ao *Marketplace Sagaz*!\n\nO que deseja fazer hoje?\n\n1️⃣ Digite *Comprar* para buscar produtos.\n2️⃣ Digite *Vender* para anunciar um produto."
            enviar_mensagem(numero, msg_menu)
            return "OK", 200

        # Verifica se o utilizador já tem um fluxo ativo
        fluxo = obter_estado(numero)

        # -------------------------------------------
        # FLUXO PRINCIPAL: SEM ESTADO ATIVO
        # -------------------------------------------
        if not fluxo:
            if "vender" in texto_lower:
                definir_estado(numero, "CAD_NOME")
                enviar_mensagem(
                    numero, "Ótimo! Vamos registar o teu produto. 🛍️\n\nQual é o *Nome* do produto?")
            elif "comprar" in texto_lower:
                definir_estado(numero, "BUSCA")
                enviar_mensagem(
                    numero, "🔍 O que estás à procura? Digite o nome do produto:")
            else:
                enviar_mensagem(
                    numero, "Diga *Olá* para ver o menu de opções. 🚀")

        # -------------------------------------------
        # FLUXO DE COMPRA: PROCURAR PRODUTO
        # -------------------------------------------
        elif fluxo["estado"] == "BUSCA":
            conexao = conectar_bd()
            cursor = conexao.cursor()
            cursor.execute(
                "SELECT * FROM produtos WHERE nome LIKE ?", (f"%{texto}%",))
            resultados = cursor.fetchall()
            conexao.close()

            if resultados:
                resposta = f"🔍 *Produtos encontrados para '{texto}':*\n"
                for p in resultados:
                    resposta += "\n-------------------------"
                    resposta += f"\n📦 *{p['nome']}*"
                    resposta += f"\n💰 Preço: {p['preco']} Kz"
                    resposta += f"\n📝 Descrição: {p['descricao']}"
                    resposta += f"\n📍 Local: {p['localizacao']}"
                    resposta += f"\n📞 Contacto vendedor: wa.me/{p['telefone']}"
                    resposta += "\n-------------------------"
                resposta += "\n\nDigite *Menu* para fazer uma nova ação."
            else:
                resposta = f"❌ Nenhum produto encontrado com o nome '{texto}'.\n\nDigite *Menu* para tentar novamente."

            limpar_estado(numero)
            enviar_mensagem(numero, resposta)

        # -------------------------------------------
        # FLUXO DE VENDA: REGISTAR PASSO A PASSO
        # -------------------------------------------
        elif fluxo["estado"] == "CAD_NOME":
            definir_estado(numero, "CAD_CATEGORIA", {"nome": texto})
            enviar_mensagem(
                numero, "Perfeito! Qual é a *Categoria* do produto? (Ex: Eletrónicos, Roupa, Carros)")

        elif fluxo["estado"] == "CAD_CATEGORIA":
            definir_estado(numero, "CAD_PRECO", {"categoria": texto})
            enviar_mensagem(
                numero, "Qual o *Preço* do produto? (Digite apenas números, ex: 15000)")

        elif fluxo["estado"] == "CAD_PRECO":
            try:
                preco_limpo = float(texto.replace(",", "."))
                definir_estado(numero, "CAD_DESCRICAO", {"preco": preco_limpo})
                enviar_mensagem(
                    numero, "Escreve uma breve *Descrição* sobre o estado do produto:")
            except ValueError:
                enviar_mensagem(
                    numero, "❌ Por favor, digite um preço válido (apenas números).")

        elif fluxo["estado"] == "CAD_DESCRICAO":
            definir_estado(numero, "CAD_LOCALIZACAO", {"descricao": texto})
            enviar_mensagem(
                numero, "Para terminar, qual é a tua *Localização*? (Ex: Luanda, Talatona...)")

        elif fluxo["estado"] == "CAD_LOCALIZACAO":
            # Guarda a última informação e transfere tudo para a tabela final de produtos
            conexao = conectar_bd()
            cursor = conexao.cursor()
            cursor.execute("""
            INSERT INTO produtos (nome, categoria, preco, descricao, telefone, email, localizacao)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                fluxo["nome"], fluxo["categoria"], fluxo["preco"],
                fluxo["descricao"], numero, "via_whatsapp@bot.com", texto
            ))
            conexao.commit()
            conexao.close()

            # Remove o utilizador da tabela de estados para fechar o ciclo
            limpar_estado(numero)
            enviar_mensagem(
                numero, "🎉 *Sucesso!* O teu produto foi registado e já pode ser pesquisado por outros utilizadores.\n\nDigite *Menu* para voltar ao início.")

    except Exception as e:
        print("Erro interno no webhook:", e)

    return "OK", 200

# Mantive as tuas rotas HTTP caso queiras monitorizar via navegador/API


@app.route("/")
def home(): return "Marketplace WhatsApp Bot Online 🚀"


@app.route("/produtos")
def listar_produtos():
    conexao = conectar_bd()
    cursor = conexao.cursor()
    cursor.execute("SELECT * FROM produtos")
    produtos = cursor.fetchall()
    conexao.close()
    return jsonify([dict(p) for p in produtos])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
