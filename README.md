# Version 3.0 – Desktop / Black Gold

Desktop-first Startseite mit Navigation, breiten Auswahlkarten, Vorschau, animierten Übergängen, Spielerlimit (3–10), zweispaltigem Post-Editor und Voting-Raster. Der 18+-Modus und die automatische Formatrotation sind fest; die Format-Chips sind informativ. Reduced Motion wird respektiert.

GitHub + Render: Dateien aus der ZIP auf Repository-Root hochladen, Web Service (Python) erstellen, Build `python -m py_compile server.py questions.py`, Start `python server.py`. `PORT` wird automatisch gelesen. Kein statisches Hosting. Spielräume bleiben im RAM. Keine externe Bibliothek erforderlich.

# OUT OF CONTEXT // AFTER DARK
Browser-Partyspiel für 3–10 Erwachsene. Keine Installation für Mitspieler. 

## Hosting
Die Anwendung benötigt einen dauerhaft laufenden Python-Webserver (Python 3.10+; keine Drittanbieterpakete). `python3 server.py` startet ihn auf 0.0.0.0:8765; die Umgebung kann `PORT` setzen. Ein Replit-Konfigurationsentwurf und ein Dockerfile liegen bei. Ein Hosting-Dienst muss die Anwendung tatsächlich veröffentlichen und HTTPS bereitstellen. Auf Replit: Dateien importieren, Startbefehl prüfen, eine dauerhaft laufende Einzelinstanz veröffentlichen. Die Konfiguration wurde nicht auf Replit getestet. Die resultierende öffentliche HTTPS-URL ist der Spiellink. Kein statisches HTML-Hosting.

## Spiel
Host erstellt Raum, verschickt Einladungslink. 3–7 Runden. Jede Runde: 35 s Antworten, 65 s Post, 65 s Voting, 35 s Auflösung; bei vollständiger Abgabe sofortige Weiterleitung. Host kann Zeit verlängern oder nächste Runde starten. Bei abgelaufener Antwortzeit wird eine neutrale Ersatzantwort eingesetzt; fehlende Posts werden nicht gewertet. Eine Stimme pro Spieler, keine Selbstwahl. Keine gültige Wahl, wenn weniger als zwei Posts vorliegen. Fiktive Accountnamen; Originalfragen und Urheber erst nach Voting. Bei Gleichstand gemeinsame Gewinner. Hall of Shame, Rematch. Musik und FX per separater Schaltfläche aktivieren. Musik wird im Browser synthetisiert, keine fremden Tonaufnahmen.

## Grenzen
Raumzustand im Arbeitsspeicher: ein einzelner Serverprozess, keine Mehrinstanz-Skalierung, bei Neustart gehen Räume verloren. Inaktive Räume werden nach zwei Stunden beim nächsten API-Aufruf gelöscht. 18+ ist Selbstauskunft, keine Altersverifikation. Keine öffentlichen Feeds. Bei aktiver Partie wird der lokale Sitzungstoken zum Wiederverbinden benötigt. Vor öffentlichem Produktivbetrieb Rate Limiting, Missbrauchsmeldung/Moderation, Persistenz und Sicherheitsprüfung ergänzen. 

## Version 2.0 – Watchfindr Edition
- Schwarz/Anthrazit, Gold #E7AB31, dunkles Gold #6A4B00. Eigenständiges OOC-Branding, kein Watchfindr-Logo.
- Drei Spielgeschwindigkeiten (Chaos, Standard, Entspannt); 3–7 Runden. Timer mit Pause/Fortsetzen und maximal drei Verlängerungen von 15 Sekunden je Phase.
- Entwürfe werden lokal und mit 250 ms Verzögerung serverseitig gesichert. Bei Ablauf wird der letzte empfangene gültige Entwurf verwendet. Ohne Antwort gibt es einen gekennzeichneten Ersatzkommentar; ohne Beitrag entfällt die Wertung. Der Profilname ist optional.
- Wiederverbindung im selben Browser via lokalem Session-Token; Wiedereinstieg über den Einladungslink, sofern der Raum noch besteht. Nach 15 Sekunden ohne Kontakt wird ein Spieler offline angezeigt, nach 30 Sekunden kann ein aktiver Spieler den Host übernehmen. Entfernen nur in der Lobby. Keine personenbezogenen Echtnamen in Posts nötig.
- Bereitschaft zur nächsten Runde, Enthaltung beim Voting, kopierbare Beiträge, Live-Vorschau, mobile Timer und Abstimmungsleiste, Strg+Enter bzw. Cmd+Enter, getrennte Lautstärkeregler.
- Musik und FX sind zunächst ausgeschaltet (Browser-Autoplay-Regeln); Lautstärke wird lokal gespeichert. Das Sounddesign wird synthetisch im Browser erzeugt.
- Automatisierter Test: `python3 test_game.py` (3/10 Spieler, je sieben Runden, geheime Daten, Selbstwahl, Timer, Entwürfe, Pause, Host-Wechsel, stale Requests, Rematch). Zusätzlich wurde die UI in Chromium mit drei simulierten API-Sitzungen geprüft. Echte öffentliche HTTPS-Bereitstellung nicht getestet.

## Aktualisierung auf Replit
ZIP in ein neues Projekt importieren oder die sechs vorhandenen Projektdateien im bestehenden Projekt ersetzen; zusätzlich test_game.py übernehmen. `python3 test_game.py` ausführen, anschließend `python3 server.py` starten und die veröffentlichte Einzelinstanz erneut veröffentlichen. Laufende Partien werden beim Neustart gelöscht. Der Link bleibt nur bei erneuter Veröffentlichung desselben bestehenden Deployments erhalten. Die Replit-Konfiguration ist ein Entwurf, keine erfolgreich getestete Cloud-Bereitstellung.
