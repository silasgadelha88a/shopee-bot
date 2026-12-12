
# BOT TOTALMENTE AUTOMÁTICO - API OFICIAL SHOPEE AFILIADO
# 100% grátis para rodar - só precisa da aprovação da API na Shopee
#
# PASSO 1 - LIBERAR A API (só tu consegue fazer):
# 1. Entra em https://affiliate.shopee.com.br
# 2. Vai em Conta > API / Desenvolvedor / API Access
# 3. Clica em Solicitar acesso / Apply
# 4. Shopee libera em 1 a 7 dias: APPID e SECRET
# Sem isso a API não responde - não tem jeito de pular.
#
# PASSO 2 - COLOCAR NO RENDER (grátis):
# Variáveis de ambiente no Render:
# TOKEN = token do BotFather
# CHAT_ID = id do grupo
# SHOPEE_APPID = teu appid
# SHOPEE_SECRET = teu secret
# SHOPEE_AFFILIATE_ID = teu id de afiliado (aparece no painel)
#
# O bot faz sozinho: busca ofertas > filtra desconto > gera teu link de afiliado > posta no grupo

import os, time, hashlib, json, random, asyncio, requests
from telegram import Bot

TOKEN = os.getenv("TOKEN", "")
CHAT_ID = os.getenv("CHAT_ID", "")
APPID = os.getenv("SHOPEE_APPID", "")
SECRET = os.getenv("SHOPEE_SECRET", "")
AFFILIATE_ID = os.getenv("SHOPEE_AFFILIATE_ID", "")

API_URL = "https://open-api.affiliate.shopee.com.br/graphql"

# --- CONFIGURA O QUE TU QUER QUE ELE POSTE ---
CATEGORIAS_QUE_VENDEM = [
    "Casa e Decoração",
    "Beleza",
    "Eletrônicos",
    "Moda",
    "Cozinha"
]
DESCONTO_MINIMO = 30  # só posta se tiver 30% OFF ou mais
COMISSAO_MINIMA = 5   # só posta se comissão for 5% ou mais

def gerar_sign(timestamp: int):
    # Assinatura oficial Shopee Affiliate API: sha256(appid + timestamp + secret)
    # Confere na documentação dentro do teu painel quando liberar
    base = f"{APPID}{timestamp}{SECRET}"
    return hashlib.sha256(base.encode()).hexdigest()

def buscar_ofertas_automatico():
    timestamp = int(time.time())
    sign = gerar_sign(timestamp)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"SHA256 Credential={APPID}, Timestamp={timestamp}, Signature={sign}"
    }

    # Query oficial: productOfferV2 - traz produtos em oferta
    query = """
    query {
      productOfferV2(
        sortType: 2
        page: 1
        limit: 50
      ) {
        nodes {
          itemId
          productName
          imageUrl
          priceMin
          priceMax
          discount
          commissionRate
          sales
          ratingStar
          productLink
        }
      }
    }
    """

    try:
        resp = requests.post(API_URL, headers=headers, json={"query": query}, timeout=20)
        data = resp.json()
        nodes = data.get("data", {}).get("productOfferV2", {}).get("nodes", [])
        return nodes
    except Exception as e:
        print(f"Erro API Shopee: {e}")
        return []

def gerar_link_afiliado(product_link: str, item_id):
    # A Shopee gera o link de afiliado via API de conversão
    # Se a tua conta já tiver conversão automática, usa o productLink + sub_id
    # Formato oficial: link original + ?affiliate_id + sub_id
    # No painel, ativa "Conversão automática de links"
    return f"{product_link}?affiliate_id={AFFILIATE_ID}&sub_id=telegram_grupo"

def filtrar_melhores(produtos):
    bons = []
    for p in produtos:
        try:
            desconto = float(p.get("discount") or 0)
            comissao = float(p.get("commissionRate") or 0)
            vendas = int(p.get("sales") or 0)
            if desconto >= DESCONTO_MINIMO and comissao >= COMISSAO_MINIMA and vendas > 100:
                bons.append(p)
        except:
            continue
    # Ordena pelos que mais vendem
    bons.sort(key=lambda x: int(x.get("sales") or 0), reverse=True)
    return bons[:10]

def montar_mensagem(p):
    nome = p.get("productName", "Achadinho Shopee")
    preco = p.get("priceMin", "")
    desconto = p.get("discount", "")
    vendas = p.get("sales", "")
    link = gerar_link_afiliado(p.get("productLink", ""), p.get("itemId"))
    return f"""🔥 ACHADINHO AUTOMÁTICO SHOPEE 🔥

{nome}

💰 {desconto}% OFF - Por apenas R$ {preco}
🔥 Já vendeu +{vendas} unidades!

🛒 Garanta aqui 👇
{link}

Corre que o estoque acaba! 🏃‍♂️💨

#AchadosShopee #Shopee #Ofertas"""

async def rodar():
    bot = Bot(token=TOKEN)
    produtos = buscar_ofertas_automatico()
    if not produtos:
        print("API não retornou produtos - verifica APPID/SECRET ou se API já foi liberada")
        # Fallback: avisa no grupo que está aguardando liberação
        return
    melhores = filtrar_melhores(produtos)
    if not melhores:
        print("Nenhum produto passou no filtro")
        return
    escolhido = random.choice(melhores[:3])
    texto = montar_mensagem(escolhido)
    foto = escolhido.get("imageUrl")
    if foto:
        try:
            await bot.send_photo(chat_id=CHAT_ID, photo=foto, caption=texto)
        except:
            await bot.send_message(chat_id=CHAT_ID, text=texto)
    else:
        await bot.send_message(chat_id=CHAT_ID, text=texto)
    print(f"Postado automático: {escolhido.get('productName')}")

if __name__ == "__main__":
    asyncio.run(rodar())
