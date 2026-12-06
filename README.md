# Stelladrop

(nome del gioco dal 3/12/2026 sera, scelto dall'utente fra nomi che non esistono negli store: «Merge Kingdom» c'era già; prima «Dal seme alle stelle», che resta il nome del mondo 1 della v2)

Gioco merge da browser: unisci due oggetti uguali per farne uno più grande, apri il cespuglio e sistema il giardino, una zona alla volta.
Tre mondi, nomi giocatore unici, salvataggio e classifica online su Firebase.

**Gioca:** https://dierv.github.io/mergetest/

Sul telefono: apri il link e usa "Aggiungi a schermata Home" per averlo come un'app, anche offline.

Il gioco è nella cartella `v2/` (l'indirizzo principale ci porta da solo). Il gioco di prima (v1) è nella cronologia, commit `d8ec9cf`.

## App per iPhone e iPad (TestFlight)
Il gioco (cartella `v3`) è anche un'app nativa con Capacitor: progetto Xcode in `ios/`, configurazione in `capacitor.config.json`
(bundle `com.diervsoft.mergeheim`, nome «Stelladrop», solo in verticale, a tutto schermo su iPad).
`python3 tools/app_www.py` prepara `app/www` (v3 + disegni e suoni della v2 che usa); `npx cap sync ios` la copia nell'app.
Su GitHub: Actions → iOS → Run workflow. Senza il segreto `ASC_KEY_P8_BASE64` compila senza firma (controllo); con il segreto
(la chiave API «GitHub Mergeheim» di App Store Connect, file `AuthKey_BL99N42GV4.p8`, in base64) firma e invia a TestFlight.
