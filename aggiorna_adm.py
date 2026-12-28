import urllib.request
import re
import io
import json
from pypdf import PdfReader

URL_PAGINA_ADM = "https://www.adm.gov.it/portale/monopoli/tabacchi/prezzi/prezzi_pubblico"

def scarica_bytes(url):
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()

def identifica_categoria(testo):
    t = testo.lower()
    if "sigaretti" in t:
        return "Sigaretti"
    elif "sigarette" in t:
        return "Sigarette"
    elif "sigari" in t:
        return "Sigari"
    elif "trinciati" in t:
        return "Trinciati"
    elif "inalazione" in t or "combustione" in t:
        return "Tabacco Riscaldato"
    elif "fiuto" in t or "mastico" in t:
        return "Fiuto e Mastico"
    return "Altri Tabacchi"

def main():
    print("Connessione alla pagina I prezzi al pubblico ADM...")
    html = scarica_bytes(URL_PAGINA_ADM).decode('utf-8', errors='ignore')

    # Trova tutti i link ai documenti PDF/documenti nella sezione principale
    links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.IGNORECASE | re.DOTALL)
    prodotti_totali = []
    codici_visti = set()

    for href, label_html in links:
        label = re.sub(r'<[^>]+>', '', label_html).strip()
        if "/documents/" not in href and ".pdf" not in href.lower():
            continue
        if not any(k in label.lower() for k in ["sigarette", "sigari", "sigaretti", "trinciati", "inalazione", "fiuto", "tabacchi"]):
            continue

        url_pdf = href if href.startswith("http") else "https://www.adm.gov.it" + href
        categoria = identifica_categoria(label)
        print(f"Scaricamento [{categoria}]: {label} -> {url_pdf}")

        try:
            dati_pdf = scarica_bytes(url_pdf)
            reader = PdfReader(io.BytesIO(dati_pdf))

            for page in reader.pages:
                testo = page.extract_text() or ""
                for riga in testo.splitlines():
                    riga = riga.strip()
                    # Cerca righe che iniziano con codice ADM (3-5 cifre) e terminano con un prezzo in euro (es. 6,50 o 120,00)
                    match = re.match(r'^(\d{3,5})\s+(.+?)\s+(\d{1,4},\d{2})(?:\s+\d{1,4},\d{2})*$', riga)
                    if match:
                        codice = match.group(1)
                        descrizione = re.sub(r'\s+', ' ', match.group(2)).strip()
                        prezzo_str = match.group(3).replace(',', '.')

                        # Se ci sono più prezzi sulla stessa riga (es. al kg e a confezione), prendiamo l'ultimo (prezzo al pubblico confezione)
                        tutti_prezzi = re.findall(r'\b(\d{1,4},\d{2})\b', riga)
                        if tutti_prezzi:
                            prezzo_str = tutti_prezzi[-1].replace(',', '.')

                        try:
                            prezzo = float(prezzo_str)
                            chiave_univoca = f"{codice}_{categoria}"
                            if prezzo > 0 and chiave_univoca not in codici_visti:
                                codici_visti.add(chiave_univoca)
                                prodotti_totali.append({
                                    "codiceAdm": codice,
                                    "categoria": categoria,
                                    "marca": descrizione,
                                    "modello": "",
                                    "formato": "Tariffa Ufficiale ADM",
                                    "prezzo": prezzo
                                })
                        except ValueError:
                            continue
        except Exception as e:
            print(f"Errore lettura PDF {url_pdf}: {e}")

    print(f"Totale prodotti estratti: {len(prodotti_totali)}")
    if len(prodotti_totali) > 20:
        with open("listino.json", "w", encoding="utf-8") as f:
            json.dump(prodotti_totali, f, ensure_ascii=False, indent=2)
        print("File listino.json aggiornato con successo!")
    else:
        print("Estrazione insufficiente, mantengo il file listino.json esistente.")

if __name__ == "__main__":
    main()
