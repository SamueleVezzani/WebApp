# ExerciseSheets

Piattaforma web per studenti universitari dove condividere e trovare materiale di studio specifico per ogni esame: esercizi, simulazioni d'esame, domande di ripasso, soluzioni e consigli.

## Descrizione

ExerciseSheets non è un semplice archivio di file, ma un ambiente di apprendimento attivo basato su tre punti:

1. **Materiale mirato e verificato:** PDF di esercizi, simulazioni d'esame e domande di ripasso, controllati prima della pubblicazione.
2. **Contesto reale del corso:** soluzioni e consigli pratici scritti da studenti che hanno già sostenuto quell'esame con quel professore.
3. **Community con punti:** ogni materiale caricato, valutazione o commento assegna punti, per incentivare contributi utili e di qualità.

## Presentazione del progetto
Puoi consultare le slide tecniche del progetto [qui](docs/ExerciseSheets_Presentazione.pdf).

## Screenshot dell'applicazione 

![Home](docs/screenshots/screenHome0.png)
*Home con i materiali più recenti*

![Login](docs/screenshots/screenLogin1.png)
*Login utente già registrato*

![Login](docs/screenshots/screenRegister2.png)
*Login utente già registrato*

![Profilo e punti](docs/screenshots/screenProfile3.png)
*Profilo utente con il punteggio accumulato*

![Ricerca materiali](docs/screenshots/screenExplore4.png)
*Ricerca per corso ed esame*

![Caricamento PDF](docs/screenshots/screenUpload5.png)
*Caricamento di un nuovo materiale*

## Indice

- [Funzionalità](#funzionalità)
- [Stack tecnologico](#stack-tecnologico)
- [Prerequisiti](#prerequisiti)
- [Installazione](#installazione)
- [Configurazione](#configurazione)
- [Struttura del progetto](#struttura-del-progetto)
- [Risoluzione dei problemi](#risoluzione-dei-problemi)
- [Informazioni sul progetto](#informazioni-sul-progetto)

## Funzionalità

- **Registrazione e login:** ogni studente ha un profilo con username, email, password, bio e area di studio.
- **Ricerca dei materiali:** si cerca per titolo, materia, parola chiave, area di studio, con un ordinamento in base alla data di pubblicazione o alla difficoltà.
- **Caricamento di PDF:** gli utenti condividono i propri materiali di studio.
- **Verifica dei materiali:** i file vengono controllati prima della pubblicazione dallo studente.
- **Anteprima dei PDF:** si può vedere il contenuto di un file prima di scaricarlo.
- **Soluzioni e consigli per corso:** gli studenti che hanno già sostenuto l'esame condividono suggerimenti.
- **Valutazioni e commenti:** ogni materiale può essere votato e commentato.
- **Sistema a punti:** si guadagnano punti caricando materiali, ricevendo valutazioni e scrivendo commenti.

## Stack tecnologico

| Ambito          | Tecnologia                                   |
| --------------- | -------------------------------------------- |
| Frontend        | SPA realizzata con Node.js e Vite (`<React>`)|
| Backend         | Python 3.14.5, Flask                         |
| Database        | PostgreSQL 17 (in container Docker Desktop)  |
| ORM e migrazioni| SQLAlchemy, Flask-Migrate, psycopg 3         |
| Gestione PDF    | PyMuPDF (validazione e anteprime)            |
| Ambiente        | Docker Compose, Node.js 22 (node:22-alpine)  |

## Prerequisiti

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (avvia il database PostgreSQL)
- [Python](https://www.python.org/) 3.14.5 e pip
- [Node.js](https://nodejs.org/) 22 e npm (per il frontend)
- [Git](https://git-scm.com/)

PostgreSQL non va installato: parte in un container Docker.

## Installazione

### 1. Clona il repository

```bash
git clone <https://github.com/SamueleVezzani/WebApp.git>
cd WebApp
```

### 2. Configura le variabili d'ambiente

```bash
cp .env.example .env
```

I valori predefiniti funzionano con il database del passo successivo.

### 3. Avvia il database

```bash
docker compose up -d
```

Parte PostgreSQL 17 in un container sulla porta `5432`.

### 4. Installa e avvia il backend

```bash
python -m venv .venv
source .venv/bin/activate        
pip install -r requirements.txt
flask --app app db upgrade       # crea le tabelle con Flask-Migrate
python app.py
```

Il backend sarà disponibile su `http://localhost:5000`.

### 5. Installa e avvia il frontend

In un secondo terminale:

```bash
cd frontend
npm install
npm run dev
```

L'applicazione sarà disponibile su `http://localhost:5173`.

> Il progetto non è pubblicato online: si avvia in locale seguendo i passaggi sopra.

## Configurazione

Le variabili d'ambiente si impostano nel file `.env` (crealo copiando `.env.example` e non committarlo mai).

Le credenziali di esempio corrispondono a quelle definite in `docker-compose.yml` e servono solo per lo sviluppo locale.

## Struttura del progetto

```
WebApp/
├── backend/             # Applicazione Flask: route, modelli, validazione PDF
├── docs/                # Screenshot e documentazione
├── frontend/            # SPA realizzata con Vite
├── migrations/          # Migrazioni del database (Flask-Migrate)
├── uploads/             # PDF caricati dagli utenti
├── app.py               # Punto di ingresso del backend
├── docker-compose.yml   # Database PostgreSQL
├── .env.example         # Esempio di variabili d'ambiente
└── README.md
```

## Risoluzione dei problemi

| Problema                                          |Soluzione   
                                             
| La porta `5432` è già occupata                    | In `docker-compose.yml` cambia `"5432:5432"` in `"5433:5432"` e aggiorna la porta in `DATABASE_URL`    

| Errore di connessione al database                 | Verifica che il container sia attivo (`docker compose ps`) e che `DATABASE_URL` sia        corretto      

| Errore `No module named 'psycopg'`                | Esegui di nuovo `pip install -r requirements.txt` con l'ambiente virtuale attivo

| Voglio azzerare il database                       | `docker compose down -v` (cancella anche i dati), poi di nuovo `docker compose up -d` e `flask --app app db upgrade` |

## Informazioni sul progetto

Progetto sviluppato completamente a scopo didattico per il corso di `<Tecnologie Web>`, `<Università di Modena e Reggio Emilia>`.

**Autore:** `<Samuele Vezzani>`

Dichiarazione uso di AI

Si dichiara che per la realizzazione del presente progetto software ci si è avvalsi dell'ausilio dei seguenti strumenti di Intelligenza
Artificiale Generativa:

Claude (Anthropic): utilizzato per la redazione e la strutturazione della documentazione (README), per la generazione di dati di prova (PDF di esercizi di esempio, utenti e materiali fittizi in formato JSON) e come supporto per chiarimenti concettuali (ad esempio build, Docker Compose, variabili d'ambiente) e aiuto nella correzione di errori e bug.
Gemini (Google): utilizzato come supporto per l'organizzazione del progetto (suddivisione in cartelle e moduli, separazione tra backend e frontend), per l'ottimizzazione dell'indicizzazione e delle performance (analisi Lighthouse, compressione delle anteprime e riduzione dei layout shift), per la stesura del foglio di stile (style.css) e per chiarimenti tecnici su singole porzioni di codice di approfondimento e generazione di parte di essi e sulla pulizia del repository.

L'architettura complessiva del software, la logica di business, la scelta dello stack tecnologico, il sistema di punteggio e reputazione, la validazione dei PDF, la progettazione del database e i flussi di interazione utente rimangono interamente frutto dell'elaborazione originale dell'autore.

L'autore dichiara di aver effettuato personalmente la verifica funzionale e di sicurezza del codice generato, assumendosi la piena e personale
responsabilità del progetto presentato.