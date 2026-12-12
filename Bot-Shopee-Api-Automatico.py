
# BOT CORRIGIDO - API OFICIAL SHOPEE - Assinatura certa
# Correção: Signature = SHA256(AppId + Timestamp + Payload + Secret)
# Payload = o JSON inteiro que vai no body: {"query": "..."}
# Antes estava sem o Payload, por isso a API recusava e voltava vazio.

import os, time, hashlib, json, random, asyncio, requests
from telegram import Bot

TOKEN = os.getenv("TOKEN", "")
CHAT_ID = os.getenv("CHAT_ID", "")
APPID = os.getenv("SHOPEE_APPID", "")
SECRET = os.getenv("SHOPEE_SECRET", "")

API_URL = "https://open-api.affiliate.shopee.com.br/graphql"

def buscar_ofertas():
    timestamp = int(time.time())
    query = """
    query {
      productOfferV2(listType: 0, sortType: 2, page: 1, limit: 50) {
        nodes {
          itemId
          shopId
          productName
          imageUrl
          priceMin
          priceMax
          price
          commissionRate
          commission
          sales
          ratingStar
          productLink
          offerLink
          priceDiscountRate
          shopName
        }
      }
    }
    """
    payload_dict = {"query": query}
    payload = json.dumps(payload_dict, separators=(',', ':'))
    # ASSINATURA CORRETA
    base = f"{APPID}{timestamp}{payload}{SECRET}"
    sign = hashlib.sha256(base.encode()).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"SHA256 Credential={APPID}, Timestamp={timestamp}, Signature={sign}"
    }
    print(f"Chamando API... timestamp={timestamp}")
    try:
        resp = requests.post(API_URL, headers=headers, data=payload, timeout=30)
        print(f"Status API: {resp.status_code}")
        print(f"Resposta API (primeiros 1000 chars): {resp.text[:1000]}")
        data = resp.json()
        if "errors" in data:
            print(f"Erro GraphQL: {data['errors']}")
            return []
        nodes = data.get("data", {}).get("productOfferV2", {}).get("nodes", [])
        print(f"Produtos recebidos: {len(nodes)}")
        return nodes
    except Exception as e:
        print(f"Erro API Shopee: {e}")
        return []

def montar_mensagem(p):
    nome = p.get("productName", "Achadinho Shopee")
    preco = p.get("priceMin") or p.get("price") or ""
    desconto = p.get("priceDiscountRate") or ""
    vendas = p.get("sales") or ""
    # offerLink já vem como link de afiliado pronto
    link = p.get("offerLink") or p.get("productLink") or ""
    try:
        desc_txt = f"{float(desconto)*100:.0f}% OFF - " if desconto else ""
    except:
        desc_txt = ""
    return f"""🔥 ACHADINHO AUTOMÁTICO SHOPEE 🔥

{nome}

💰 {desc_txt}Por apenas R$ {preco}
🔥 Já vendeu +{vendas} unidades!

🛒 Garanta aqui 👇
{link}

Corre que o estoque acaba! 🏃‍♂️💨

#AchadosShopee #Shopee #Ofertas"""

async def rodar():
    bot = Bot(token=TOKEN)
    produtos = buscar_ofertas()
    if not produtos:
        print("API não retornou produtos")
        return
    # Filtra: só com venda e comissão
    bons = []
    for p in produtos:
        try:
            vendas = int(p.get("sales") or 0)
            if vendas > 50 and p.get("offerLink"):
                bons.append(p)
        except:
            continue
    print(f"Produtos filtrados: {len(bons)}")
    if not bons:
        print("Nenhum produto passou no filtro")
        return
    bons.sort(key=lambda x: int(x.get("sales") or 0), reverse=True)
    escolhido = random.choice(bons[:5])
    texto = montar_mensagem(escolhido)
    foto = escolhido.get("imageUrl")
    print(f"Postando: {escolhido.get('productName')}")
    if foto:
        try:
            await bot.send_photo(chat_id=CHAT_ID, photo=foto, caption=texto)
        except Exception as e:
            print(f"Erro ao enviar foto: {e}")
            await bot.send_message(chat_id=CHAT_ID, text=texto)
    else:
        await bot.send_message(chat_id=CHAT_ID, text=texto)
    print("Postado com sucesso!")

if __name__ == "__main__":
    asyncio.run(rodar())
