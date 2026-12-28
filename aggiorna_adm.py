import urllib.request
import re
import csv
import io
import json

# Pagina ufficiale ADM dei listini tabacchi lavorati
URL_PAGINA_ADM = "https://adm.gov.it"

def scarica_testo(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode('utf-8', errors='ignore')

def main():
    print("Accesso al portale ADM...")
    html = scarica_testo(URL_PAGINA_ADM)
    
    # Cerca tutti i link ai file CSV ufficiali pubblicati nella pagina ADM
    links_csv = re.findall(r'href=["\']([^"\']+\.csv[^"\']*)["\']', html, re.IGNORECASE)
    prodotti_totali = []

    for link in set(links_csv):
        url_completo = link if link.startswith("http") else "https://adm.gov.it" + link
        print(f"Scaricamento listino: {url_completo}")
        try:
            contenuto_csv = scarica_testo(url_completo)
            # Identifica la categoria dal nome del file o dall'intestazione
            cat = "Tabacchi"
            low = url_completo.lower()
            if "sigarette" in low: cat = "Sigarette"
            elif "sigaretti" in low: cat = "Sigaretti"
            elif "sigari" in low: cat = "Sigari"
            elif "trinciati" in low: cat = "Trinciati"
            elif "inalazione" in low or "riscaldato" in low: cat = "Tabacco Riscaldato"

            reader = csv.reader(io.StringIO(contenuto_csv), delimiter=';')
            for riga in reader:
                if len(riga) >= 4:
                    codice = riga[0].strip()
                    if not codice.isdigit():
                        continue
                    marca_modello = riga[1].strip()
                    formato = riga[2].strip() if len(riga) > 2 else "Confezione standard"
                    prezzo_str = riga[-1].strip().replace(',', '.')
                    try:
                        prezzo = float(re.sub(r'[^\d.]', '', prezzo_str))
                        if prezzo > 0:
                            prodotti_totali.append({
                                "codiceAdm": codice,
                                "categoria": cat,
                                "marca": marca_modello,
                                "modello": "",
                                "formato": formato,
                                "prezzo": prezzo
                            })
                    except ValueError:
                        continue
        except Exception as e:
            print(f"Errore su {url_completo}: {e}")

    if len(prodotti_totali) > 10:
        with open("listino.json", "w", encoding="utf-8") as f:
            json.dump(prodotti_totali, f, ensure_ascii=False, indent=2)
        print(f"Successo! Aggiornati {len(prodotti_totali)} prodotti.")
    else:
        print("Nessun nuovo CSV rilevato o formato cambiato, mantengo listino precedente.")

if __name__ == "__main__":
    main()
