import sys
import os
import asyncio
from fastapi import FastAPI
from playwright.async_api import async_playwright

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

app = FastAPI()

# Artık linkimiz /video_bul/movie/tt123 VEYA /video_bul/tv/tt123 şeklinde olacak
@app.get("/video_bul/{tip}/{imdb_id}")
async def video_bul(tip: str, imdb_id: str, sezon: int = 1, bolum: int = 1):
    
    # 1. AŞAMA: SİLAHLARI HAZIRLA (Dizi mi, Film mi?)
    kaynaklar = []
    
    if tip == "movie":
        kaynaklar.append(f"https://vidapi.ru/embed/movie/{imdb_id}")
        kaynaklar.append(f"https://vidsrc.me/embed/movie?imdb={imdb_id}")
    elif tip == "tv":
        kaynaklar.append(f"https://vidapi.ru/embed/tv/{imdb_id}/{sezon}/{bolum}")
        kaynaklar.append(f"https://vidsrc.me/embed/tv?imdb={imdb_id}&season={sezon}&episode={bolum}")
    else:
        return {"durum": "Hata", "mesaj": "Tip sadece 'movie' veya 'tv' olabilir."}

    yakalanan_link = None
    suanki_hedef = "" # Döngüde hangi API'de olduğumuzu tutacak
    
    # 2. AŞAMA: GÖRÜNMEZ TARAYICIYLA AVA ÇIK (headless=True yaptık, arka planda gizli çalışacak)
    async with async_playwright() as p:
        tarayici = await p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-setuid-sandbox'])
        sekme = await tarayici.new_page()
        
        # AĞ DİNLEYİCİSİ
        def istek_yakala(istek):
            nonlocal yakalanan_link
            if ".m3u8" in istek.url or ".mp4" in istek.url:
                yakalanan_link = istek.url
                
        sekme.on("request", istek_yakala)
        
        # KANDIRMACA SİTEMİZ (Frame Busting'i aşmak için)
        async def sahte_site_yap(route):
            html_icerik = f'''
            <!DOCTYPE html>
            <html style="width:100%; height:100%; margin:0;">
            <body style="width:100%; height:100%; margin:0; background:black;">
                <iframe src="{suanki_hedef}" style="width:100%; height:100%; border:none;"></iframe>
            </body>
            </html>
            '''
            await route.fulfill(body=html_icerik, content_type="text/html")
            
        await sekme.route("*://*benim-uygulamam.com/*", sahte_site_yap)
        
        # 3. AŞAMA: YEDEKLİ DÖNGÜ SİSTEMİ
        for kaynak in kaynaklar:
            suanki_hedef = kaynak
            
            try:
                await sekme.goto("https://benim-uygulamam.com/")
                await sekme.wait_for_timeout(5000) # Sayfanın yüklenmesi için 5 saniye bekle
            except Exception:
                pass
            
            # Eğer linki bulduysak diğer alternatif API'yi denemeye gerek yok, hemen döngüyü kır!
            if yakalanan_link:
                break
                
        await tarayici.close()
            
    if yakalanan_link:
        return {
            "durum": "Basarili", 
            "tip": tip,
            "film_id": imdb_id,
            "video_kaynagi": yakalanan_link
        }
    else:
        return {
            "durum": "Bulunamadi",
            "mesaj": "Tüm alternatif kaynaklar (VidAPI ve VidSrc) denendi ama video bulunamadı."
        }

if __name__ == "__main__":
    import uvicorn
    # Render'ın sistemden otomatik atadığı kapı (Port) numarasını alıyoruz
    port = int(os.environ.get("PORT", 8000))
    
    # host="0.0.0.0" yaparak kapıları tüm internete ve dış dünyaya açıyoruz!
    uvicorn.run("main:app", host="0.0.0.0", port=port)
