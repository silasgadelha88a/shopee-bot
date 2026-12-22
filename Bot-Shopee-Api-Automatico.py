
# BOT V4 - ANTI-REPETICAO
# Corrige: antes sempre pegava sortType=2, page=1, top 5 -> repetia os mesmos.
# Agora: pagina aleatoria 1-10, sortType aleatorio, escolhe entre 50, e salva historico em posted.json pra nao repetir.

import os, time, hashlib, json, random, asyncio, requests
from telegram import Bot

TOKEN = os.getenv("TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()
APPID = os.getenv("SHOPEE_APPID", "").strip()
SECRET = os.getenv("SHOPEE_SECRET", "").strip()
API_URL = "https://open-api.affiliate.shopee.com.br/graphql"
HIST_FILE = "posted.json"

def carregar_historico():
    try:
        with open(HIST_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return set(str(x) for x in data)
    except:
        return set()

def salvar_historico(hist):
    try:
        with open(HIST_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted(list(hist))[-500:], f)  # guarda ultimos 500
    except Exception as e:
        print(f"Erro salvar historico: {e}")

def tentar(payload_str):
    timestamp = int(time.time())
    base = f"{APPID}{timestamp}{payload_str}{SECRET}"
    sign = hashlib.sha256(base.encode()).hexdigest()
    headers = {"Content-Type": "application/json", "Authorization": f"SHA256 Credential={APPID}, Timestamp={timestamp}, Signature={sign}"}
    try:
        resp = requests.post(API_URL, headers=headers, data=payload_str, timeout=30)
        data = resp.json()
        if "errors" not in data and data.get("data", {}).get("productOfferV2"):
            return data["data"]["productOfferV2"]["nodes"]
        print(f"Tentativa falhou: {resp.text[:300]}")
        return None
    except Exception as e:
        print(f"Erro API: {e}")
        return None

def buscar_ofertas():
    # VARIA A CADA HORA
    pagina = random.randint(1, 3)
    sort = 2  # 2 = maior desconto / oferta relampago
    print(f"Buscando: pagina={pagina} sortType={sort}")
    query = f"query {{ productOfferV2(listType: 0, sortType: {sort}, page: {pagina}, limit: 50) {{ nodes {{ itemId shopId productName imageUrl priceMin priceMax shopName productLink offerLink commissionRate sales ratingStar priceDiscountRate commission price }} }} }}"
    # Variante 1 - JSON compacto
    p1 = json.dumps({"query": query}, separators=(',', ':'))
    r = tentar(p1)
    if r is not None:
        return r
    # Variante 2 - str(dict) na assinatura mas envia JSON compacto
    p_str = str({"query": query})
    timestamp = int(time.time())
    base = f"{APPID}{timestamp}{p_str}{SECRET}"
    sign = hashlib.sha256(base.encode()).hexdigest()
    headers = {"Content-Type": "application/json", "Authorization": f"SHA256 Credential={APPID}, Timestamp={timestamp}, Signature={sign}"}
    try:
        resp = requests.post(API_URL, headers=headers, data=p1, timeout=30)
        data = resp.json()
        if "errors" not in data and data.get("data", {}).get("productOfferV2"):
            return data["data"]["productOfferV2"]["nodes"]
    except Exception as e:
        print(f"Erro variante 2: {e}")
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
    hist = carregar_historico()
    print(f"Historico: {len(hist)} produtos ja postados")
    produtos = buscar_ofertas()
    if not produtos:
        print("API nao retornou produtos")
        return
    # Filtra ja postados + com vendas e link
    novos = []
    for p in produtos:
        iid = str(p.get("itemId"))
        if iid in hist:
            continue
        try:
                 if int(p.get("sales") or 0) > 30 and float(p.get("priceDiscountRate") or 0) >= 0.40 and p.get("offerLink"):
                novos.append(p)
        except:
            continue
    print(f"Novos disponiveis: {len(novos)} de {len(produtos)}")
    # Se todos ja foram postados, limpa historico e usa todos de novo
    if not novos:
        print("Todos ja postados, limpando historico e usando lista cheia")
        hist = set()
       novos = [p for p in produtos if p.get("offerLink") and float(p.get("priceDiscountRate") or 0) >= 0.40]
        if not novos:
            print("Nenhum produto com link")
            return
    escolhido = random.choice(novos)
    texto = montar_mensagem(escolhido)
    foto = escolhido.get("imageUrl")
    print(f"Postando NOVO: {escolhido.get('productName')} id={escolhido.get('itemId')}")
    if foto:
        try:
            await bot.send_photo(chat_id=CHAT_ID, photo=foto, caption=texto)
        except Exception as e:
            print(f"Erro foto: {e}")
            await bot.send_message(chat_id=CHAT_ID, text=texto)
    else:
        await bot.send_message(chat_id=CHAT_ID, text=texto)
    # Salva no historico
    hist.add(str(escolhido.get("itemId")))
    salvar_historico(hist)
    print("Postado com sucesso e salvo no historico!")

if __name__ == "__main__":
    asyncio.run(rodar())
