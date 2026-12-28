import urllib.request
import re
import io
import json
from pypdf import PdfReader

BASE_ADM = "https://www." + "adm.gov.it"
URL_PAGINA_ADM = BASE_ADM + "/portale/monopoli/tabacchi/prezzi/prezzi_pubblico"

def scarica_bytes(url):
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()

def identifica_categoria(testo):
    t = testo.lower()
    if "sigaretti" in t: return "Sigaretti"
    if "sigarette" in t: return "Sigarette"
    if "sigari" in t: return "Sigari"
    if "trinciati" in t: return "Trinciati"
    if "inalazione" in t or "combustione" in t: return "Tabacco Riscaldato"
    if "fiuto" in t or "mastico" in t: return "Fiuto e Mastico"
    return "Altri Tabacchi"

def main():
    print("Connessione a: " + URL_PAGINA_ADM)
    html = scarica_bytes(URL_PAGINA_ADM).decode('utf-8', errors='ignore')

    links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.IGNORECASE | re.DOTALL)
    prodotti_totali = []
    codici_visti = set()

    for href, label_html in links:
        label = re.sub(r'<[^>]+>', '', label_html).strip()
        if not any(k in label.lower() for k in ["sigarette", "sigari", "sigaretti", "trinciati", "inalazione", "fiuto", "tabacchi da fumo"]):
            continue
        if "archivio" in href.lower() or "provvedimenti" in href.lower():
            continue

        url_pdf = href if href.startswith("http") else BASE_ADM + href
        categoria = identifica_categoria(label)
        print(f"Trovato link [{categoria}]: {label}")

        try:
            dati_pdf = scarica_bytes(url_pdf)
            if not dati_pdf.startswith(b'%PDF'):
                print(" -> Non e un PDF diretto, salto.")
                continue

            reader = PdfReader(io.BytesIO(dati_pdf))
            print(f" -> PDF aperto ({len(reader.pages)} pagine)")

            for idx_p, page in enumerate(reader.pages):
                testo = page.extract_text() or ""
                righe = testo.splitlines()
                if idx_p == 0:
                    print(" -> Esempio prime righe PDF:", righe[:8])

                for riga in righe:
                    riga = re.sub(r'\s+', ' ', riga).strip()
                    cod_match = re.search(r'\b(\d{3,6})\b', riga)
                    prezzi_match = re.findall(r'\b(\d{1,4},\d{2})\b', riga)

                    if cod_match and prezzi_match:
                        codice = cod_match.group(1)
                        prezzo_str = prezzi_match[-1].replace(',', '.')
                        desc = riga.replace(codice, '', 1)
                        for p in prezzi_match:
                            desc = desc.replace(p, '')
                        desc = re.sub(r'\s+', ' ', desc).strip(" -|")

                        try:
                            prezzo = float(prezzo_str)
                            chiave = f"{codice}_{categoria}"
                            if len(desc) >= 2 and 0.5 <= prezzo <= 2000 and chiave not in codici_visti:
                                codici_visti.add(chiave)
                                prodotti_totali.append({
                                    "codiceAdm": codice,
                                    "categoria": categoria,
                                    "marca": desc,
                                    "modello": "",
                                    "formato": "Tariffa Ufficiale ADM",
                                    "prezzo": prezzo
                                })
                        except ValueError:
                            continue
        except Exception as e:
            print(f"Errore su {url_pdf}: {e}")

    print(f"Totale prodotti estratti: {len(prodotti_totali)}")
    if len(prodotti_totali) > 20:
        with open("listino.json", "w", encoding="utf-8") as f:
            json.dump(prodotti_totali, f, ensure_ascii=False, indent=2)
        print("SUCCESSO: listino.json aggiornato!")

if __name__ == "__main__":
    main()
