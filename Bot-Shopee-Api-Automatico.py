
# BOT V3 - Testa todas as formas de assinatura até acertar
# Motivo do erro anterior: a Shopee calcula a assinatura em cima do texto EXATO enviado.
# Qualquer espaço/aspas diferente já dá "Invalid Signature".
# Esse código testa 5 formatos e usa o primeiro que funcionar.

import os, time, hashlib, json, random, asyncio, requests
from telegram import Bot

TOKEN = os.getenv("TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()
APPID = os.getenv("SHOPEE_APPID", "").strip()
SECRET = os.getenv("SHOPEE_SECRET", "").strip()
API_URL = "https://open-api.affiliate.shopee.com.br/graphql"

QUERY = """query { productOfferV2(listType: 0, sortType: 2, page: 1, limit: 50) { nodes { itemId shopId productName imageUrl priceMin priceMax shopName productLink offerLink commissionRate sales ratingStar priceDiscountRate commission price } } }"""

def tentar(payload_str, nome_variante):
    timestamp = int(time.time())
    base = f"{APPID}{timestamp}{payload_str}{SECRET}"
    sign = hashlib.sha256(base.encode()).hexdigest()
    headers = {"Content-Type": "application/json", "Authorization": f"SHA256 Credential={APPID}, Timestamp={timestamp}, Signature={sign}"}
    print(f"Tentando {nome_variante}...")
    try:
        resp = requests.post(API_URL, headers=headers, data=payload_str, timeout=30)
        print(f"  Status: {resp.status_code} - {resp.text[:300]}")
        data = resp.json()
        if "errors" not in data and data.get("data", {}).get("productOfferV2"):
            print(f"  FUNCIONOU! Variante: {nome_variante}")
            return data["data"]["productOfferV2"]["nodes"]
        return None
    except Exception as e:
        print(f"  Erro: {e}")
        return None

def buscar_ofertas():
    print(f"APPID usado: {APPID[:4]}... (tamanho {len(APPID)}) SECRET tamanho {len(SECRET)}")
    # Variante 1: JSON compacto sem espaços (o que estávamos usando)
    p1 = json.dumps({"query": QUERY}, separators=(',', ':'))
    r = tentar(p1, "1-JSON-compacto")
    if r is not None: return r
    # Variante 2: JSON com espaços padrão do Python
    p2 = json.dumps({"query": QUERY})
    r = tentar(p2, "2-JSON-com-espacos")
    if r is not None: return r
    # Variante 3: representação Python do dict (aspas simples) - formato dos exemplos da Shopee
    p3_dict = {"query": QUERY}
    p3_str = str(p3_dict)  # {'query': '...'}
    # Para enviar, ainda manda JSON, mas assina com o str(dict)
    # Aqui tentamos assinar com str(dict) mas enviar JSON compacto
    timestamp = int(time.time())
    base = f"{APPID}{timestamp}{p3_str}{SECRET}"
    sign = hashlib.sha256(base.encode()).hexdigest()
    headers = {"Content-Type": "application/json", "Authorization": f"SHA256 Credential={APPID}, Timestamp={timestamp}, Signature={sign}"}
    print("Tentando 3-str(dict)-assinatura...")
    try:
        resp = requests.post(API_URL, headers=headers, data=p1, timeout=30)
        print(f"  Status: {resp.status_code} - {resp.text[:300]}")
        data = resp.json()
        if "errors" not in data and data.get("data", {}).get("productOfferV2"):
            print("  FUNCIONOU! Variante: 3-str(dict)")
            return data["data"]["productOfferV2"]["nodes"]
    except Exception as e:
        print(f"  Erro: {e}")
    # Variante 4: só a query, sem JSON
    r = tentar(QUERY, "4-so-query")
    if r is not None: return r
    # Variante 5: sem payload na assinatura (formato antigo)
    timestamp = int(time.time())
    base = f"{APPID}{timestamp}{SECRET}"
    sign = hashlib.sha256(base.encode()).hexdigest()
    headers = {"Content-Type": "application/json", "Authorization": f"SHA256 Credential={APPID}, Timestamp={timestamp}, Signature={sign}"}
    print("Tentando 5-sem-payload...")
    try:
        resp = requests.post(API_URL, headers=headers, data=p1, timeout=30)
        print(f"  Status: {resp.status_code} - {resp.text[:300]}")
        data = resp.json()
        if "errors" not in data and data.get("data", {}).get("productOfferV2"):
            print("  FUNCIONOU! Variante: 5-sem-payload")
            return data["data"]["productOfferV2"]["nodes"]
    except Exception as e:
        print(f"  Erro: {e}")
    print("Nenhuma variante funcionou - confere se SHOPEE_APPID e SHOPEE_SECRET no GitHub estão iguais ao painel da Shopee, sem espaço no começo/fim")
    return []

def montar_mensagem(p):
    nome = p.get("productName", "Achadinho Shopee")
    preco = p.get("priceMin") or p.get("price") or ""
    desconto = p.get("priceDiscountRate") or ""
    vendas = p.get("sales") or ""
    link = p.get("offerLink") or p.get("productLink") or ""
    try:
        desc_txt = f"{float(desconto)*100:.0f}% OFF - " if desconto else ""
    except:
        desc_txt = ""
    return f"🔥 ACHADINHO AUTOMÁTICO SHOPEE 🔥\n\n{nome}\n\n💰 {desc_txt}Por apenas R$ {preco}\n🔥 Já vendeu +{vendas} unidades!\n\n🛒 Garanta aqui 👇\n{link}\n\nCorre que o estoque acaba! 🏃‍♂️💨\n\n#AchadosShopee #Shopee #Ofertas"

async def rodar():
    bot = Bot(token=TOKEN)
    produtos = buscar_ofertas()
    if not produtos:
        print("API não retornou produtos")
        return
    bons = []
    for p in produtos:
        try:
            if int(p.get("sales") or 0) > 50 and p.get("offerLink"):
                bons.append(p)
        except:
            continue
    print(f"Produtos filtrados: {len(bons)} de {len(produtos)}")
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
            print(f"Erro foto: {e}")
            await bot.send_message(chat_id=CHAT_ID, text=texto)
    else:
        await bot.send_message(chat_id=CHAT_ID, text=texto)
    print("Postado com sucesso!")

if __name__ == "__main__":
    asyncio.run(rodar())
