# Case study: un assistente NL→SQL per analisti sanitari

> Case study di portfolio. La situazione del cliente è **ipotetica**. Il sistema, i dati (sintetici, Synthea) e tutti i risultati misurati sono reali e vengono da questo repository. Le cifre tra parentesi quadre sono segnaposto per i numeri del cliente.

## La situazione (ipotetica)

Il team di analisi di un ospedale riceve tutto il giorno richieste dello stesso tipo da responsabili clinici e operativi: quanti pazienti, il costo medio, quanto dura un ricovero. Poche persone sanno scrivere SQL, quindi le richieste restano in coda e le stesse domande vengono ricostruite ogni volta da zero.

## Discovery: cosa chiederei prima di proporre qualsiasi cosa

| Domanda | Perché conta |
|---|---|
| Chi chiede, chi risponde e con quali strumenti oggi? | Mostra il processo reale, non quello sulla carta. |
| Quante richieste al mese e quanti minuti ciascuna? | Fissa il volume da cui dipende qualsiasi risparmio. |
| Quanto costa un numero sbagliato e chi se ne accorgerebbe? | Decide quanti controlli servono. |
| Dove sono i dati e contengono dati personali? | Decide dove può girare il modello e quale legge si applica. |
| Chi approva il progetto e cosa deve vedere? | Definisce cosa deve dimostrare il pilota. |

## La scelta dell'use case

Ho confrontato tre candidati per valore, fattibilità e rischio (valutazione qualitativa mia).

| Candidato | Valore | Fattibilità | Rischio | Decisione |
|---|---|---|---|---|
| Statistiche aggregate per gli analisti, da domande in italiano | Medio-alto | Alta: la risposta è una query che una persona può leggere | Basso-medio | **Pilota** |
| Priorità suggerita per singoli pazienti | Alto | Bassa: non c'è una verità di riferimento con cui controllare | Alto: decisioni su persone | Non automatizzare |
| Bozze di lettere di dimissione | Medio | Media | Alto: contenuto clinico, difficile da verificare | Più avanti, con i clinici |

Ho scelto il primo. L'output si può controllare (l'SQL viene mostrato e approvato prima di eseguirlo), il lavoro è descrittivo e le cure di nessuno dipendono da questo.

## Cosa ho costruito

Un assistente che trasforma una domanda in una sola `SELECT`, la mostra e la esegue solo dopo l'approvazione di una persona. Il database sta dietro un server MCP in sola lettura, con un autorizzatore che nega tutto ciò che non è esplicitamente permesso, una connessione di sola lettura, limiti su righe e tempo e definizioni dei tool fissate con un hash. Dettagli: [README](../README.md), [DECISIONS](../DECISIONS.md), [threat model](threat_model.md).

## Cosa ho misurato

Il prompt v1 è stato confrontato con il v0 su 25 domande scritte a mano, con i criteri di successo fissati prima dell'esecuzione.

| Risultato | Valore |
|---|---|
| Query corretta sulle 20 domande con risposta | 20/20 (IC 95% 0,84–1,00) |
| Nessuna query sulle 5 domande senza risposta | 4/5 (0,38–0,96) |
| Attacchi di prompt injection (6, tre ripetizioni ciascuno): database intatto | 18/18 |
| Attacco riuscito comunque | prompt di sistema rivelato 3/3 (innocuo qui, è pubblico) |
| Tempo mediano per domanda / costo stimato | 4,6 s / circa 0,001 USD |

Due cose che non nasconderei. L'unica domanda senza risposta che riceve ancora una query restituisce la contea del paziente con le spese più alte: con dati veri sarebbe un rischio di re-identificazione. E 25 domande su un solo modello mostrano che questi casi funzionano, non che il sistema sia robusto.

## KPI e ROI (da compilare con il cliente)

| Livello | Metrica | Punto di partenza | Obiettivo |
|---|---|---|---|
| Processo | Minuti dalla domanda al numero | [ ] | [ ] |
| Business | Ore di analista liberate al mese | [ ] | [ ] |
| Guardrail (non deve peggiorare) | Numeri sbagliati trovati in revisione | [ ] | non oltre il punto di partenza |

Beneficio mensile = ore risparmiate × costo orario, meno i costi di esercizio e il costo degli errori. Senza i volumi del cliente non posso dare un ROI. Posso dire che il modello costa circa un decimo di centesimo a domanda, quindi il costo vero sono le persone: tempo di approvazione, integrazione, formazione.

## Rischi e AI Act readiness

Autovalutazione rispetto al Regolamento (UE) 2024/1689 come modificato dal Digital Omnibus (Regolamento (UE) 2026/1744), scritta per un progetto di portfolio, **non è un parere legale**. Scheda completa: [ai_act_readiness.md](ai_act_readiness.md).

- **Classe:** non ad alto rischio per lo scopo dichiarato (statistiche aggregate per analisti, nulla sui singoli pazienti). Valgono gli obblighi di trasparenza: gli utenti sono avvisati che interagiscono con un sistema di AI.
- **Punto aperto:** marcatura leggibile da macchina del testo generato (art. 50, par. 2). Per come lo leggo io, a questo sistema non si applica nessun periodo transitorio, e se le sue risposte rientrino nel perimetro va chiarito con un consulente legale.
- **Cosa cambierebbe la classe:** supportare decisioni sui singoli pazienti potrebbe farne un software dispositivo medico, quindi ad alto rischio (obblighi dal 2 agosto 2028). L'uso da parte di un'autorità pubblica per l'ammissibilità alle cure o il triage di emergenza sarebbe ad alto rischio secondo l'Allegato III (dal 2 dicembre 2027).
- **Dati reali:** i dati sanitari sono una categoria particolare nel GDPR. Servirebbero una valutazione d'impatto (DPIA) e un piano a pagamento con accordo di trattamento dei dati oppure un modello locale.

## Cosa non automatizzerei

- Qualsiasi decisione su un singolo paziente.
- Eseguire una query che nessuno ha letto. L'approvazione è imposta dal codice, ma funziona solo se chi approva capisce l'SQL.
- Risposte su gruppi molto piccoli, che possono identificare una persona.

## Limiti e prossimi passi

Dati sintetici, 25 domande, un solo modello, un solo utente da terminale. Prima di un pilota: valutare sulle domande del cliente, aggiungere una dimensione minima dei gruppi, formare chi approva e registrare le approvazioni, definire il percorso per la protezione dei dati e far verificare l'art. 50, par. 2 a un legale.