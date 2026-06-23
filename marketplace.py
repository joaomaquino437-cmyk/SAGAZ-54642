import sqlite3


# CONEXÃO COM A BASE DE DADOS
conexao = sqlite3.connect("marketplace.db")
cursor = conexao.cursor()


# CRIAÇÃO DA TABELA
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

conexao.commit()


# REGISTRAR PRODUTO
def registrar_produto():

    print("\n=== REGISTRO DE PRODUTO ===")

    nome = input("Nome do produto: ")
    categoria = input("Categoria: ")
    preco = float(input("Preço: "))
    descricao = input("Descrição: ")
    telefone = input("Telefone: ")
    email = input("Email: ")
    localizacao = input("Localização: ")

    cursor.execute("""
    INSERT INTO produtos
    (nome, categoria, preco, descricao, telefone, email, localizacao)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        nome,
        categoria,
        preco,
        descricao,
        telefone,
        email,
        localizacao
    ))

    conexao.commit()

    print("\n✅ Produto registrado com sucesso!")


# PROCURAR PRODUTO
def procurar_produto():

    print("\n=== PESQUISAR PRODUTO ===")

    pesquisa = input("Digite o nome do produto: ")

    cursor.execute("""
    SELECT * FROM produtos
    WHERE nome LIKE ?
    """, (f"%{pesquisa}%",))

    resultados = cursor.fetchall()

    if len(resultados) == 0:
        print("\nNenhum produto encontrado.")
        return

    for produto in resultados:

        print("\n-------------------------")
        print("ID:", produto[0])
        print("Nome:", produto[1])
        print("Categoria:", produto[2])
        print("Preço:", produto[3])
        print("Descrição:", produto[4])
        print("Telefone:", produto[5])
        print("Email:", produto[6])
        print("Localização:", produto[7])
        print("-------------------------")


# LISTAR TODOS OS PRODUTOS
def listar_produtos():

    cursor.execute("""
    SELECT * FROM produtos
    """)

    produtos = cursor.fetchall()

    if len(produtos) == 0:
        print("\nNenhum produto cadastrado.")
        return

    print("\n=== TODOS OS PRODUTOS ===")

    for produto in produtos:

        print("\n-------------------------")
        print("ID:", produto[0])
        print("Nome:", produto[1])
        print("Categoria:", produto[2])
        print("Preço:", produto[3])
        print("Descrição:", produto[4])
        print("Telefone:", produto[5])
        print("Email:", produto[6])
        print("Localização:", produto[7])
        print("-------------------------")


# APAGAR PRODUTO
def apagar_produto():

    id_produto = input("\nDigite o ID do produto: ")

    cursor.execute("""
    DELETE FROM produtos
    WHERE id = ?
    """, (id_produto,))

    conexao.commit()

    print("\n✅ Produto removido com sucesso!")


# MENU PRINCIPAL
while True:

    print("\n==============================")
    print("      MERCADO ONLINE")
    print("==============================")

    print("1 - Registrar Produto")
    print("2 - Procurar Produto")
    print("3 - Listar Produtos")
    print("4 - Apagar Produto")
    print("5 - Sair")

    opcao = input("\nEscolha uma opção: ")

    if opcao == "1":
        registrar_produto()

    elif opcao == "2":
        procurar_produto()

    elif opcao == "3":
        listar_produtos()

    elif opcao == "4":
        apagar_produto()

    elif opcao == "5":
        print("\nEncerrando sistema...")
        break

    else:
        print("\n❌ Opção inválida!")


# FECHAR CONEXÃO
conexao.close()
