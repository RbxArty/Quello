# Copyright (c) 2026 Quello. All rights reserved.
from .en import TEXTS as EN

TEXTS = dict(EN)
TEXTS.update({
    'language_english': '🇬🇧 Englisch',
    'language_russian': '🇷🇺 Russisch',
    'language_german': '🇩🇪 Deutsch',
    'language_french': '🇫🇷 Französisch',
    'language_italian': '🇮🇹 Italienisch',
    'german': '🇩🇪 Deutsch',
    'french': '🇫🇷 Französisch',
    'italian': '🇮🇹 Italienisch',
    'unknown': 'Unbekannt',
    'not_found': 'Nicht gefunden',
    'not_configured': 'Nicht konfiguriert',
    'qotd_not_configured': '❌ QOTD ist noch nicht eingerichtet. Der Serverinhaber muss zuerst `/setup` ausführen.',
    'allowed_role_not_configured': '❌ Die QOTD-Managerrolle ist nicht eingerichtet. Bitte führe zuerst `/setup` aus.',
    'no_permission_qotd': '❌ Du hast keine Berechtigung für diesen Befehl.',
    'invalid_qotd_channel': '❌ Der ausgewählte QOTD-Kanal ist kein Textkanal.',
    'database_save_failed': '❌ Die QOTD konnte nicht gespeichert werden.',
    'send_forbidden': '❌ Mir fehlen die Berechtigungen, um in diesem Kanal Nachrichten zu senden.',
    'publish_failed': '❌ Die QOTD konnte nicht veröffentlicht werden.',
    'published': '✅ Frage #{number} wurde in {channel} veröffentlicht!',
    'suggested_by': '\n\nVorgeschlagen von {user}',
    'counter_reset_failed': '❌ Der QOTD-Zähler konnte nicht zurückgesetzt werden.',
    'counter_reset_global': '✅ Der gemeinsame QOTD-Zähler für alle Sprachen wurde zurückgesetzt.',
    'stats_title': '📊 QOTD-Statistiken',
    'stats_description': 'Statistiken für **{guild}**',
    'english': '🇬🇧 Englisch',
    'russian': '🇷🇺 Russisch',
    'total': '📚 Gesamt',
    'stat_total': 'Gesamt: **{value}**',
    'stat_this_month': 'Diesen Monat: **{value}**',
    'stat_current_counter': 'Aktuelle QOTD-Nummer: **#{value}**',
    'stat_all_questions': 'Alle Fragen: **{value}**',
    'stat_this_week': 'Diese Woche: **{value}**',
    'history_title': '📚 QOTD-Verlauf',
    'page_of': 'Seite **{page}** von **{total}**',
    'history_empty': '📚 Es gibt noch keine QOTDs im Verlauf.',
    'history_failed': '❌ Der QOTD-Verlauf konnte nicht geladen werden.',
    'leaderboard_title': '🏆 QOTD-Bestenliste',
    'leaderboard_title_en': '🏆 QOTD-Bestenliste — Englisch',
    'leaderboard_title_ru': '🏆 QOTD-Bestenliste — Russisch',
    'leaderboard_failed': '❌ Die Bestenliste konnte nicht geladen werden.',
    'leaderboard_creators_title': '📝 QOTD-Ersteller',
    'leaderboard_responders_title': '💬 QOTD-Antwortende',
    'leaderboard_creator_label': 'Fragen',
    'leaderboard_responder_label': 'Antworten',
    'leaderboard_empty_creators': 'Es wurden noch keine QOTDs erstellt.',
    'leaderboard_empty_responders': 'Es wurden noch keine QOTD-Antworten gespeichert.',
    'field_language': '🌐 Sprache',
    'field_author': '👤 Autor',
    'field_qotd_id': '🆔 QOTD-ID',
    'field_created': '📅 Erstellt',
    'field_channel': '📍 Kanal',
    'field_message_id': '💬 Nachrichten-ID',
    'field_message': '🔗 Nachricht',
    'jump_to_message': 'Zur Nachricht springen',
    'mention_role': '🏷️ Erwähnungsrolle',
    'allowed_role': '👤 Erlaubte Rolle',
    'qotd_channel': '📝 QOTD-Kanal',
    'announcement_channel': 'Ankündigungskanal',
    'config_not_configured': '❌ QOTD wurde noch nicht eingerichtet.',
    'setup_saved': '✅ QOTD-Einstellungen gespeichert!',
    'help_title': '🤖 QOTD-Bot — Hilfe',
    'help_description': 'Hier sind alle verfügbaren Befehle:',
    'help_qotd': '📝 QOTD',
    'help_stats': '📊 Statistiken',
    'help_management': '⚙️ Verwaltung',
    'help_other': 'ℹ️ Sonstiges',
    'dashboard': 'Dashboard',
    'terms': 'Nutzungsbedingungen',
    'privacy': 'Datenschutzerklärung',
    'footer': 'QOTD-Bot • Quello',
    'setup_language_en': 'English',
    'setup_language_ru': 'Русский',
    'setup_language_de': 'Deutsch',
    'setup_language_fr': 'Français',
    'setup_language_it': 'Italiano',
    'config_bot_language': '🌐 Bot-Sprache',
    'previous': 'Zurück',
    'next': 'Weiter',
    'refresh': 'Aktualisieren',
    'buttons_owner': '❌ Diese Schaltflächen gehören der Person, die die Protokolle geöffnet hat.',
    'audit_title': '🛡️ Audit-Protokoll',
    'audit_entry': 'Audit-Eintrag Nr. {id}',
    'audit_showing': '**{start}–{end}** von **{total}** Audit-Ereignissen angezeigt',
    'audit_empty': 'Es wurden noch keine Audit-Ereignisse aufgezeichnet.',
    'audit_empty_field': 'Audit-Protokoll',
    'audit_page': 'Seite {page}/{total} • Audit-Protokoll',
    'audit_failed': '❌ Das Audit-Protokoll konnte nicht geladen werden.',
    'audit_update_failed': '❌ Das Audit-Protokoll konnte nicht aktualisiert werden.',
    'confirm_button': 'Bestätigen',
    'cancel_button': 'Abbrechen',
    'setup_confirm': '⚠️ Bitte überprüfe die QOTD-Einstellungen und bestätige das Speichern:',
    'setup_cancelled': '❌ Einrichtung abgebrochen. Es wurde nichts geändert. Bitte führe `/setup` erneut aus.',
    'reset_confirm': '⚠️ QOTD-Zähler zurücksetzen? Dieser Vorgang kann nicht rückgängig gemacht werden.',
    'reset_cancelled': 'Zurücksetzen abgebrochen. Bei Bedarf `/reset` erneut ausführen.',
    'reset_logs_confirm': '⚠️ Alle normalen QOTD-Protokolle dieses Servers löschen? Dieser Vorgang kann nicht rückgängig gemacht werden.',
    'reset_logs_cancelled': 'Löschen der Protokolle abgebrochen. Bei Bedarf `/reset_logs` erneut ausführen.',
    'setting_on': 'Aktiviert',
    'setting_off': 'Deaktiviert',
    'me_title': 'Deine QOTD-Statistiken',
    'me_description': 'Persönliche Aktivität für {user}',
    'me_answers': 'Beantwortete Fragen',
    'me_created': 'Erstellte Fragen',
    'me_streak': 'Aktuelle Serie',
    'me_streak_days': '{value} Tage',
    'week_question_title': 'Frage der Woche',
    'week_question_responses': 'Einzigartige Teilnehmende',
    'week_question_empty': 'In den letzten sieben Tagen wurden noch keine QOTDs veröffentlicht.',
                        'achievement_catalog_title': 'Quello-Erfolge',
    'achievement_catalog_description': 'Integrierte Erfolge werden automatisch durch einzigartige QOTD-Antworten und Antwortserien freigeschaltet.',
    'achievement_unlocked_label': 'Freigeschaltet',
    'achievement_pending_label': 'Die Bedingungen sind noch nicht festgelegt.',
    'achievement_disabled_label': 'Diese Kategorie ist auf diesem Server deaktiviert.',
    'achievement_unlocked': 'Freigeschaltet',
    'achievement_locked': 'Gesperrt',
    'achievement_rarity_label': 'Seltenheit',
    'achievement_category_label': 'Kategorie',
    'achievement_requirement_label': 'Bedingung',
    'achievement_info_title': 'Erfolg: {name}',
    'achievement_info_description': '{description}',
    'achievement_info_progress': 'Fortschritt: **{current}/{target}**',
    'achievement_settings_title': 'Erfolge-Einstellungen',
    'achievement_settings_updated': 'Erfolge-Einstellungen aktualisiert.',
    'achievement_category_status': '{category}: **{status}**',
    'achievement_notifications_status': 'Freischaltungsbenachrichtigungen: **{status}**',
    'achievement_notifications_on': 'Ein',
    'achievement_notifications_off': 'Aus',
    'achievement_enabled': 'Aktiviert',
    'achievement_disabled': 'Deaktiviert',
    'achievement_unlocked_dm': '🏆 Erfolg freigeschaltet: **{name}** ({rarity})',
    'achievement_help_title': 'Erfolge',
    'achievement_help_text': '`/achievements` — Erfolge-Katalog anzeigen\n`/my_achievements` — Eigene Erfolge und Fortschritt anzeigen\n`/achievement_info` — Informationen zu einem Erfolg\n`/achievement_leaderboard` — Server-Bestenliste der Erfolge\n`/achievement_settings` — Kategorien und Benachrichtigungen verwalten',
    'achievement_settings_invalid': 'Wähle eine Kategorie mit enabled oder ändere notifications.',
    'achievement_failed': 'Erfolge konnten nicht geladen werden. Versuche es später erneut.',

    'link_achievements': 'Erfolge-Seite öffnen',

    'link_config': 'Server-Konfiguration öffnen',

    'link_global_leaderboard': 'Globale Leaderboards',

    'link_leaderboard': 'Server-Leaderboard',

    'link_stats': 'Server-Statistiken',

    'link_suggestions': 'QOTD-Vorschläge',

    'force_leave_deny': 'Nur der Quello-Besitzer kann diesen Befehl verwenden.',

    'force_leave_not_found': 'Quello ist kein Mitglied eines Servers mit dieser ID.',

    'force_leave_no_channel': 'Der Community-Updates-Kanal ist nicht eingerichtet — der Grund ging nur per DM an den Serverinhaber.',

    'force_leave_done': 'Quello hat **{guild}** verlassen.',


    'force_leave_announce': '⚡ Quello verlässt diesen Server auf Anweisung des Quello-Besitzers. Grund: {reason}',
    'force_leave_owner_dm': 'Hallo! Quello hat deinen Server **{guild}** auf Anfrage des Quello-Bot-Besitzers verlassen. Grund: {reason}',
    'force_leave_channel_ok': 'Der Grund wurde im Community-Updates-Kanal veröffentlicht.',
    'force_leave_owner_ok': 'Der Grund wurde dem Serverinhaber per DM gesendet.',
    'force_leave_owner_fail': 'DM an den Serverinhaber nicht möglich (DMs könnten geschlossen sein).',

    'wipe_server_desc': 'Nur Serverinhaber: löscht ALLE Quello-Daten dieses Servers (Fragen, Antworten, Logs), außer /setup',
    'wipe_all_desc': 'Nur Quello-Ersteller: löscht ALLE gespeicherten Daten aller Server (jeweils ohne /setup)',
    'wipe_denied': 'Nur der Serverinhaber oder der Quello-Bot-Inhaber kann diesen Befehl verwenden.',
    'wipe_denied_all': 'Nur der Quello-Ersteller kann diesen Befehl verwenden.',
    'wipe_confirm': '⚠️ **UNUMKEHRBAR.** Alle Quello-Daten von **{guild}** werden gelöscht: Fragen, Antworten, Antworttexte, Vorschläge, Logs, Zähler, Discovery-Eintrag und Portal. Die /setup-Konfiguration (Kanal, Rollen, Sprache) und der Veröffentlichungsplan bleiben. Fortfahren? Audit-Logs werden niemals gelöscht.',
    'wipe_confirm_all': '⚠️ **UNUMKEHRBAR.** Alle Quello-Daten JEDES Servers ({guilds}) werden gelöscht: Fragen, Antworten, Antworttexte, Vorschläge, Logs, Zähler, Einträge, Portale. Jeder Server behält seine /setup-Konfiguration. Fortfahren? Audit-Logs werden niemals gelöscht. Auch globale Errungenschaften werden gelöscht.',
    'wipe_done': '🧹 Fertig. Daten von **{guild}** gelöscht: {summary}',
    'wipe_done_all': '🧹 Fertig. {guilds} Server gelöscht. Gesamt: {summary}',
    'wipe_all_owner_dm': '🧹 Löschen aller Daten abgeschlossen. {guilds} Server verarbeitet (/setup-Konfigurationen blieben erhalten). Gesamt: {summary}',
    'undo_hint': 'Zum Rückgängigmachen innerhalb von 7 Tagen /undo_wipe {batch} ausführen.',
    'undo_wipe_desc': 'Nur Quello-Ersteller: einen gelöschten Batch aus dem 7-Tage-Papierkorb wiederherstellen',
    'undo_wipe_invalid': 'Die Batch-ID muss eine Zahl sein.',
    'undo_wipe_not_found': 'Batch {batch} ist nicht im Papierkorb (unbekannt oder älter als 7 Tage).',
    'undo_wipe_available': 'Verfügbare Batches: {batches}',
    'undo_wipe_done': '✅ Batch {batch} wiederhergestellt: {summary}',
    'weekly_summary': '📊 **Wochenrückblick** — QOTDs veröffentlicht: **{qotds}**, Antworten: **{answers}**.\nTop-Antwortende dieser Woche:\n{top}',
    'weekly_summary_channel': 'Kanal des Wochenrückblicks',
    'qotd_preview_title': 'QOTD-Vorschau — noch nichts veröffentlicht',
    'qotd_question_empty': 'Bitte schreibe eine Frage.',
    'qotd_preview_question': 'Frage',
    'qotd_preview_channel': 'Kanal',
    'qotd_preview_ping': 'Ping',
    'qotd_preview_language': 'Sprache',
    'qotd_preview_category': 'Kategorie',
    'qotd_preview_suggested': 'Vorgeschlagen von',
    'qotd_preview_hint': 'Alles prüfen, bei Bedarf einen Parameter ändern, dann veröffentlichen.',
    'qotd_confirm_publish': 'Veröffentlichen',
    'qotd_preview_cancel': 'Abbrechen',
    'qotd_change_select': 'Was möchtest du ändern?',
    'qotd_param_question': 'Frage',
    'qotd_param_language': 'Sprache',
    'qotd_param_channel': 'Kanal',
    'qotd_param_ping': 'Ping',
    'qotd_ping_none': 'Kein Ping',
    'qotd_ping_label_default': 'Wie konfiguriert',
    'qotd_ping_label_none': 'Kein Ping',
    'qotd_ping_label_everyone': '@everyone',
    'qotd_ping_label_here': '@here',
    'qotd_ping_label_role': 'Nur die Erwähnungsrolle',
    'qotd_preview_cancelled': 'Abgebrochen — nichts wurde veröffentlicht.',
    'qotd_preview_expired': 'Vorschau abgelaufen. Führe /qotd erneut aus.',
    'weekly_top_line': '{place}. {name} — {answers} Antworten',
    'weekly_top_none': 'Diese Woche noch niemand in der Rangliste.',
    'wipe_empty': 'Nichts zu löschen — keine Daten für diesen Server gefunden.',
    'wipe_cancelled': '❌ Löschvorgang abgebrochen. Nichts wurde geändert. Bitte den Befehl erneut ausführen.',
'category_help_title': 'QOTD-Kategorien',
'category_help': 'Verwende `/qotd_category`, um serverbezogene Kategorien zu verwalten. `/qotd` und `/random_qotd` akzeptieren eine optionale Kategorie. Ohne Auswahl wählt `/random_qotd` zufällig eine Kategorie.',
'category_label': 'Kategorie',
    'category_none': 'Keine Kategorie',
'category_list': '**QOTD-Kategorien**\n{categories}',
    'category_name_required': 'Gib für diese Aktion einen Kategorienamen an.',
    'category_created': 'Kategorie **{name}** wurde erstellt.',
    'category_deleted': 'Kategorie **{name}** wurde gelöscht. Bestehende QOTDs bleiben erhalten, ihre Kategorie wird entfernt.',
    'category_not_found': 'Kategorie nicht gefunden. Verfügbare Kategorien: {categories}',
    'category_invalid': 'Kategorie konnte nicht verarbeitet werden: {error}',
'random_qotd_success': '✨ Zufällige QOTD **#{number}** wurde in **#{channel}** erstellt und veröffentlicht.',
    'random_qotd_failed': '❌ Quello konnte keine zufällige QOTD erstellen oder veröffentlichen. Prüfe die Groq-API-Konfiguration und die Kanalberechtigungen des Bots.',
    'schedule_permission': '❌ Nur der Serverinhaber, Bot Owner oder ein Mitglied mit Administratorrechten darf Scheduled QOTD verwalten.',
    'schedule_enabled': 'Aktiviert',
    'schedule_disabled': 'Deaktiviert',
    'schedule_every_1': 'Jede Stunde',
    'schedule_every_6': 'Alle 6 Stunden',
    'schedule_every_12': 'Alle 12 Stunden',
    'schedule_every_24': 'Alle 24 Stunden',
})


# Additional translations for diagnostics, moderation, configuration and scheduling.
TEXTS.update({'qotd_title': '# QOTD {number}:',
 'not_configured_command_channel': 'Nicht konfiguriert — verwendet den Kanal des Befehls',
 'maintenance_enabled': '🔧 Der QOTD-Wartungsmodus wurde aktiviert.',
 'maintenance_disabled': '✅ Der QOTD-Wartungsmodus wurde deaktiviert.',
 'lock_enabled': '🔒 Das Erstellen von QOTDs wurde gesperrt.',
 'lock_disabled': '🔓 Das Erstellen von QOTDs wurde freigegeben.',
 'qotd_duplicate_interaction': 'Diese QOTD-Anfrage wurde bereits verarbeitet.',
 'qotd_maintenance': '🔧 QOTD wird derzeit gewartet. Bitte versuche es später erneut.',
 'qotd_locked': '🔒 Das Erstellen von QOTDs ist auf diesem Server derzeit gesperrt.',
 'diag_bot_connected': 'Bot verbunden',
 'diag_target_channel': 'Zielkanal',
 'diag_view_channel': 'Kanal ansehen',
 'diag_send_messages': 'Nachrichten senden',
 'diag_text_channel': 'Textkanal',
 'diag_create_threads': 'Öffentliche Threads erstellen',
 'diag_send_thread_messages': 'Nachrichten in Threads senden',
 'diag_everyone_thread_replies': '@everyone kann in Threads antworten',
 'diag_everyone_thread_replies_denied': 'Für @everyone in diesem Kanal verweigert',
 'diag_db_connection': 'Datenbankverbindung',
 'diag_db_integrity': 'Datenbankintegrität',
 'diag_sqlite_journal': 'SQLite-Journal',
 'diag_audit_worker': 'Audit-Prozess',
 'diag_qotd_records': 'QOTD-Einträge',
 'diag_audit_records': 'Audit-Einträge',
 'diag_action_logs': 'Aktionsprotokolle',
 'audit_filters_title': 'Filter',
 'audit_filters': 'Status: {status} · Name: {name} · Benutzer: {user}',
 'diag_latest_backup': 'Letzte Datenbanksicherung',
 'diag_unlinked_threads': 'QOTD-Threads, die auf Wiederherstellung warten',
 'diag_version': 'Bot-Version',
 'diag_latency': 'Latenz: {value:.0f} ms',
 'diag_gateway_not_ready': 'Gateway ist nicht bereit',
 'diag_no_backup': 'Noch keine Sicherung vorhanden',
 'diag_integrity_unavailable': 'Integritätsprüfung konnte nicht ausgeführt werden',
 'diagnostics_footer': 'Abgeschlossen in {elapsed:.0f} ms',
 'diagnostics_refresh_failed': '❌ Diagnose konnte nicht aktualisiert werden. Bitte versuche es erneut.',
 'diag_check_ok': 'OK',
 'diag_check_unavailable': 'Nicht verfügbar',
 'diag_pending': 'Ausstehend',
 'diag_worker_running': 'Worker läuft',
 'diag_yes': 'Ja',
 'diag_no': 'Nein',
 'diagnostics_title': 'Quello-Diagnose',
 'diagnostics_description': 'Systemprüfungen für {channel}',
 'command_error': '❌ Beim Ausführen des Befehls ist ein Fehler aufgetreten.',
 'server_only': '❌ Dieser Befehl kann nur auf einem Server verwendet werden.',
 'admin_or_owner_only': '❌ Nur der Bot-Inhaber, Serverinhaber oder Mitglieder mit '
                        'Discord-Administratorrechten können diesen Befehl verwenden.',
 'owner_only': '❌ Nur der Serverinhaber oder Bot-Inhaber kann diesen Befehl verwenden.',
 'bot_not_configured': '❌ Der Bot ist nicht konfiguriert. Verwende zuerst /setup.',
 'setup_required': '❌ Der Bot wurde auf diesem Server noch nicht eingerichtet. Verwende zuerst `/setup` oder '
                   'richte ihn über das Dashboard ein: <{url}>',
 'invalid_qotd_role': '❌ Die konfigurierte QOTD-Rolle wurde auf diesem Server nicht gefunden. Bitte führe '
                      '`/setup` erneut aus.',
 'thread_name': 'QOTD {number}',
 'delete_permission': '❌ Du hast keine Berechtigung, diese QOTD zu löschen.',
 'edit_permission': '❌ Du hast keine Berechtigung, diese QOTD zu bearbeiten.',
 'qotd_not_found_message': '❌ Für diesen Discord-Nachrichtenlink wurde keine QOTD gefunden.',
 'delete_db_failed': '❌ Die QOTD konnte nicht aus der Datenbank gelöscht werden.',
 'deleted': '✅ QOTD #{number} wurde gelöscht.',
 'deleted_message_failed': '⚠️ QOTD #{number} wurde aus der Datenbank gelöscht, aber die Discord-Nachricht und/oder der Thread '
                           'konnte nicht gelöscht werden.',
 'no_saved_channel': '❌ Für diese QOTD ist kein Kanal gespeichert.',
 'channel_not_found': '❌ Der QOTD-Kanal wurde nicht gefunden.',
 'message_not_found': '❌ Die Discord-Nachricht der QOTD wurde nicht gefunden.',
 'message_access_denied': '❌ Ich habe keine Berechtigung, auf die QOTD-Nachricht zuzugreifen.',
 'message_fetch_failed': '❌ Die QOTD-Nachricht konnte nicht abgerufen werden.',
 'qotd_role_not_found': '❌ Die konfigurierte QOTD-Rolle wurde nicht gefunden.',
 'message_edit_denied': '❌ Ich habe keine Berechtigung, die QOTD-Nachricht zu bearbeiten.',
 'message_no_longer_exists': '❌ Die QOTD-Nachricht existiert nicht mehr.',
 'message_edit_failed': '❌ Die QOTD-Nachricht konnte nicht bearbeitet werden.',
 'database_update_failed': '❌ Die Discord-Nachricht wurde bearbeitet, aber die Datenbank konnte nicht '
                           'aktualisiert werden.',
 'edited': '✅ QOTD #{number} wurde bearbeitet.',
 'logs_reset_failed': '❌ Die QOTD-Protokolle konnten nicht zurückgesetzt werden.',
 'logs_reset': '✅ {count} QOTD-Protokolle wurden gelöscht.',
 'stats_failed': '❌ QOTD-Statistiken konnten nicht abgerufen werden.',
 'info_title': '📋 QOTD #{number}',
 'config_title': '⚙️ QOTD-Konfiguration',
 'config_description': 'Konfiguration für **{guild}**',
 'invalid_announcement_channel': '❌ Der Ankündigungskanal muss zu diesem Server gehören.',
 'announcement_channel_permissions': '❌ Quello benötigt im Ankündigungskanal die Berechtigungen „Kanal '
                                     'ansehen“, „Nachrichten senden“ und „Links einbetten“.',
 'invalid_mention_role': '❌ Ungültige Erwähnungsrollen-ID für diesen Server.',
 'invalid_allowed_role': '❌ Ungültige ID der erlaubten Rolle für diesen Server.',
 'logs_title': '📋 QOTD-Protokolle',
 'logs_showing': 'Zeige **{start}–{end}** von **{total}** Protokollen',
 'logs_no_match': 'Keine Protokolle entsprechen den ausgewählten Filtern.',
 'filters': '🔎 Filter',
 'filter_action': 'Aktion: `{action}`',
 'filter_user': 'Benutzer: {user}',
 'filter_qotd': 'QOTD-ID: `#{id}`',
 'action_all': 'Alle Aktionen',
 'action_create': 'Erstellt',
 'action_edit': 'Bearbeitet',
 'action_delete': 'Gelöscht',
 'action_reset': 'Zähler zurückgesetzt',
 'action_config': 'Konfiguration geändert',
 'log_create': 'QOTD erstellt',
 'log_edit': 'QOTD bearbeitet',
 'log_delete': 'QOTD gelöscht',
 'log_reset': 'Zähler zurückgesetzt',
 'log_config': 'Konfiguration geändert',
 'log_unknown': 'Unbekannt',
 'log_qotd': '❓ QOTD: **#{number}**',
 'log_qotd_id': '❓ QOTD-ID: `{id}`',
 'log_details': '📝 {details}',
 'log_time': '🕒 `{time}`',
 'logs_page': 'Seite {page}/{total} • QOTD-Protokolle',
 'logs_failed': '❌ QOTD-Protokolle konnten nicht abgerufen werden.',
 'setup_language_en': 'Englisch',
 'logs_update_failed': '❌ Protokolle konnten nicht aktualisiert werden.',
 'confirm_buttons_owner': '❌ Diese Schaltflächen gehören der Person, die den Befehl ausgeführt hat.',
 'confirm_timeout': '⌛ Zeitüberschreitung bei der Bestätigung. Es wurde nichts geändert. Bitte führe den '
                    'Befehl erneut aus.',
 'confirm_action_failed': '❌ Beim Anwenden der Änderungen ist ein Fehler aufgetreten. Bitte führe den Befehl '
                          'erneut aus.',
 'edit_cancelled': '❌ Bearbeitung abgebrochen. Es wurde nichts geändert. Bitte führe `/edit` erneut aus.',
 'delete_cancelled': '❌ Löschung abgebrochen. Es wurde nichts geändert. Bitte führe `/delete` erneut aus.',
 'invalid_message_link': '❌ Ungültiger Discord-Nachrichtenlink. Bitte verwende das Format '
                         'https://discord.com/channels/server-id/channel-id/message-id.',
 'qotd_too_long': '❌ Der formatierte QOTD-Beitrag überschreitet das Discord-Limit von 2.000 Zeichen. Kürze '
                  'die Frage oder entferne optionale Erwähnungen.',
 'suggestion_empty': 'Bitte gib eine Frage ein.',
 'suggestion_submit_failed': '❌ Dein Vorschlag konnte nicht gespeichert werden. Bitte versuche es erneut.',
 'suggestions_empty': 'Es gibt keine ausstehenden QOTD-Vorschläge.',
 'suggestion_review_denied': '❌ Du hast keine Berechtigung, Vorschläge zu prüfen.',
 'suggestion_author': 'Vorgeschlagen von',
 'suggestion_language': 'Sprache',
 'suggestion_approve_button': 'Genehmigen',
 'suggestion_reject_button': 'Ablehnen',
 'suggestion_already_reviewed': 'Dieser Vorschlag wurde bereits geprüft.',
 'suggestion_rejected': 'Vorschlag **#{id}** wurde abgelehnt.\n**Begründung:** {reason}',
 'suggestion_publish_failed': '❌ Der Vorschlag konnte nicht veröffentlicht werden. Er wurde zurück in die '
                              'Warteschlange gestellt.',
 'suggestion_approved_log': 'Vorschlag #{id} wurde genehmigt und veröffentlicht.',
 'config_unsaved': '{count} ungespeicherte Änderung(en)',
 'config_pick_role': 'Wähle eine Rolle…',
 'config_pick_channel': 'Wähle einen Textkanal…',
 'config_pick_language': 'Wähle die Bot-Sprache…',
 'config_enable_button': 'Aktivieren',
 'config_disable_button': 'Deaktivieren',
 'config_clear_button': 'Leeren',
 'config_save_button': 'Änderungen speichern',
 'config_discard_button': 'Verwerfen',
 'config_saved': '✅ Konfiguration aktualisiert.',
 'config_discarded': 'Änderungen verworfen. Es wurde nichts geändert.',
 'config_nothing_to_save': 'Es gibt noch keine Änderungen zum Speichern.',
 'config_save_failed': '❌ Änderungen konnten nicht gespeichert werden. Bitte führe `/config` erneut aus.',
 'config_editor_expired': '⌛ Der Konfigurationseditor ist abgelaufen. Nicht gespeicherte Änderungen wurden '
                          'nicht übernommen. Führe `/config` erneut aus.',
 'suggestion_withdraw_button': 'Meinen Vorschlag löschen',
 'suggestion_withdrawn': '🗑️ Vorschlag **#{id}** wurde gelöscht. Du kannst jetzt einen neuen senden.',
 'suggestion_withdraw_unavailable': 'Dieser Vorschlag kann nicht mehr gelöscht werden: Er wird bereits '
                                    'geprüft oder wurde schon geprüft.',
 'suggestion_reject_reason_label': 'Ablehnungsgrund',
 'suggestion_reject_reason_placeholder': 'Der Verfasser erhält diesen Grund.',
 'suggestion_reason_invalid': '❌ Bitte gib einen Grund an (mindestens {min_length} Zeichen). Der Vorschlag '
                              'bleibt in der Warteschlange.',
 'suggestion_dm_failed': 'ℹ️ Ich konnte dem Verfasser keine Direktnachricht senden (Direktnachrichten sind '
                         'deaktiviert).',
 'schedule_editor_title': 'Einstellungen für geplante QOTDs',
 'schedule_editor_status': 'Status',
 'schedule_editor_time': 'Erste Veröffentlichungszeit',
 'schedule_editor_interval': 'Wiederholungsintervall',
 'schedule_editor_timezone': 'Zeitzone',
 'schedule_editor_interval_value': 'Alle {interval} Stunden',
 'schedule_editor_hint': 'Wähle die zu ändernden Einstellungen und speichere oder verwerfe deine Änderungen.',
 'schedule_editor_unsaved': 'Ungespeicherte Änderungen: {count}',
 'schedule_editor_enable': 'Zeitplan aktivieren',
 'schedule_editor_disable': 'Zeitplan deaktivieren',
 'schedule_editor_interval_placeholder': 'Wiederholungsintervall auswählen',
 'schedule_editor_edit_time': 'Uhrzeit und Zeitzone bearbeiten',
 'schedule_editor_time_label': 'Erste Veröffentlichungszeit (HH:MM)',
    'schedule_time_applied': 'Zeit im Editor übernommen.',
 'schedule_editor_timezone_label': 'IANA-Zeitzone',
 'schedule_editor_modal_title': 'Zeit und Zeitzone des Zeitplans bearbeiten',
 'schedule_editor_saved': '✅ Einstellungen für geplante QOTDs gespeichert.',
 'schedule_editor_discarded': 'Änderungen verworfen.',
 'schedule_editor_expired': 'Dieser Zeitplan-Editor ist abgelaufen. Führe `/schedule_config` erneut aus.',
 'schedule_invalid': '❌ Ungültige Zeitplaneinstellung: {error}',
 'setup_permission_denied': '❌ Nur der Serverinhaber, Bot-Inhaber oder ein Mitglied mit '
                            'Discord-Administratorrechten darf /setup verwenden.',
 'dashboard': 'Dashboard',
 'setup_language_de': 'Deutsch',
 'setup_language_fr': 'Französisch',
 'setup_language_it': 'Italienisch'})

# Additional translations for help, moderation and schedule summaries.
TEXTS.update({'help_qotd': '📝 QOTD',
 'help_qotd_text': '`/qotd` — Eine neue Frage des Tages erstellen (verwendet die Serversprache und den '
                   'konfigurierten QOTD-Kanal)\n'
                   '`/random_qotd` — Eine KI-generierte QOTD erstellen und sofort veröffentlichen\n'
                   '`/edit` — Eine bestehende QOTD bearbeiten\n'
                   '`/delete` — Eine bestehende QOTD löschen\n'
                   '`/info` — Informationen zu einer QOTD anzeigen',
 'help_stats_text': '`/stats` — QOTD-Statistiken für diesen Server anzeigen\n'
                    '`/leaderboard` — QOTD-Bestenliste anzeigen\n'
                    '`/history` — QOTD-Verlauf anzeigen\n'
                    '`/me` — Deine persönlichen QOTD-Statistiken anzeigen\n'
                    '`/question_week` — Die QOTD mit den meisten Antworten dieser Woche anzeigen',
 'help_management_text': '`/setup` — QOTD-Rollen, einen gemeinsamen QOTD-Kanal, die Bot-Sprache und einen '
                         'optionalen Ankündigungskanal konfigurieren; für Serveradministratoren\n'
                         '`/schedule_qotds` — KI-generierte QOTDs alle 1, 6, 12 oder 24 Stunden '
                         'konfigurieren (Administratoren)\n'
                         '`/schedule_config` — Einstellungen für geplante QOTDs mit einem interaktiven '
                         'Editor anzeigen und bearbeiten (Administratoren)\n'
                         '`/config` — QOTD-Einstellungen anzeigen und bearbeiten\n'
                         '`/logs` — QOTD-Protokolle anzeigen\n'
                         '`/audit_log` — Detailliertes Interaktions-Auditprotokoll anzeigen (nur Inhaber)\n'
                         '`/reset` — QOTD-Zähler zurücksetzen (nur Inhaber)\n'
                         '`/reset_logs` — Alle gespeicherten Protokolle zurücksetzen (nur Inhaber)\n'
                         '`/maintenance` — QOTD-Wartungsmodus aktivieren oder deaktivieren (nur Inhaber)\n'
                         '`/lock` — QOTD-Erstellung sperren oder freigeben (nur Inhaber)\n'
                         '`/diagnostics` — Bot-Status, Berechtigungen und Datenbank prüfen (nur Inhaber)\n'
                         '`/suggest` — Eine QOTD-Idee zur Moderation einreichen\n'
                         '`/suggestions` — Ausstehende Ideen prüfen (genehmigen oder mit Begründung '
                         'ablehnen)\n`/qotd_category` — QOTD-Kategorien dieses Servers anzeigen, erstellen oder löschen',
 'help_other_text': '`/help` — Dieses Hilfemenü anzeigen',
 'log_detail_created': 'QOTD #{number} erstellt. Discord-Nachrichten-ID: {message_id}. Frage: {question}',
    'log_detail_reset_global': 'Der gemeinsame QOTD-Zähler für alle Sprachen wurde zurückgesetzt.',
 'log_detail_deleted': 'QOTD #{number} gelöscht. Discord-Nachrichten-ID: {message_id}. Frage: {question}. '
                       'Discord-Nachricht gelöscht: {deleted}',
 'log_detail_edited': 'Frage geändert von: {old_question} -> {question}. Discord-Nachrichten-ID: '
                      '{message_id}',
 'edit_confirm': '⚠️ Bitte bestätige die Bearbeitung von QOTD #{number}:\n'
                 '\n'
                 '**Alte Frage:**\n'
                 '> {old_question}\n'
                 '\n'
                 '**Neue Frage:**\n'
                 '> {question}',
 'delete_confirm': '⚠️ Bitte bestätige das Löschen von QOTD #{number}. Die Discord-Nachricht und der zugehörige Thread werden ebenfalls '
                   'gelöscht. Dies kann nicht rückgängig gemacht werden.\n'
                   '\n'
                   '> {question}',
 'log_detail_setup': 'QOTD-Konfiguration geändert:\n'
                     '👤 Erwähnungsrolle: {mention_role}\n'
                     '🛡️ Erlaubte Rolle: {allowed_role}\n'
                     '📝 QOTD-Kanal: {qotd_channel}\n'
                     '📢 Ankündigungskanal: {announcement_channel}\n'
                     '🌐 Bot-Sprache: {bot_language}\n'
                     '@everyone: {mention_everyone}\n'
                     '@here: {mention_here}',
 'suggestion_submitted': '✅ Vorschlag **#{id}** wurde zur Prüfung an die Moderatoren gesendet. Während du '
                         'wartest, kannst du ihn mit der Schaltfläche unten löschen.',
 'suggestion_review_title': 'Ausstehender Vorschlag #{id}',
 'suggestion_approved': '✅ Vorschlag **#{id}** wurde als QOTD **#{number}** in {channel} veröffentlicht.',
 'config_editor_hint': 'Wähle unten eine Einstellung zum Ändern aus. Es wird nichts gespeichert, bis du auf '
                       '**Änderungen speichern** klickst. Um eine Rolle nicht mehr zu erwähnen, wähle '
                       '**Erwähnungsrolle** und klicke auf **Leeren**; @everyone und @here können auch ohne '
                       'Rolle aktiviert bleiben.',
 'config_select_placeholder': 'Wähle eine Einstellung zum Ändern…',
 'log_detail_config_edit': 'QOTD-Konfiguration geändert: {changes}',
 'suggestion_limit_reached': '❌ Du hast bereits einen Vorschlag **#{id}**, der auf Prüfung wartet:\n'
                             '> {question}\n'
                             'Du kannst einen neuen Vorschlag senden, nachdem die Moderatoren ihn geprüft '
                             'haben, oder diesen mit der Schaltfläche unten löschen.',
 'suggestion_too_short': '❌ Diese Frage ist zu kurz. Bitte schreibe eine vollständige Frage (mindestens '
                         '{min_length} Zeichen und zwei Wörter).',
 'suggestion_junk': '❌ Das sieht nicht wie eine echte Frage aus. Bitte schreibe etwas Sinnvolles.',
 'suggestion_review_footer': 'Vorschlag {current} von {total}',
 'suggestion_reject_modal_title': 'Vorschlag #{id} ablehnen',
 'suggestion_dm_approved': '✅ Dein Vorschlag **#{id}** auf **{server}** wurde genehmigt und als QOTD '
                           '**#{number}** veröffentlicht.\n'
                           '{url}\n'
                           '\n'
                           '{question}',
 'suggestion_dm_rejected': '❌ Dein Vorschlag **#{id}** auf **{server}** wurde abgelehnt.\n'
                           '**Begründung:** {reason}\n'
                           '\n'
                           '{question}\n'
                           '\n'
                           'Du kannst mit `/suggest` einen neuen Vorschlag senden.',
 'schedule_status': '**Geplante QOTD**\n'
                    'Status: {status}\n'
                    'Erste Veröffentlichungszeit: `{time}`\n'
                    'Intervall: alle {interval} Stunden\n'
                    'Zeitzone: `{timezone}`\n'
                    '\n'
                    'Verwende `/schedule_qotds` mit `enabled`, `time`, `timezone` oder `interval`, um die '
                    'Einstellungen zu ändern.',
 'schedule_editor_description': 'Überprüfe und bearbeite den wiederkehrenden QOTD-Zeitplan für **{guild}**. '
                                'Änderungen werden erst nach dem Speichern übernommen.',
 'schedule_updated': 'Geplante QOTD {status}.\n'
                     'Erste Veröffentlichungszeit: `{time}` · Alle {interval} Stunden · Zeitzone: '
                     '`{timezone}`\n'
                     'Die Sprache der Frage richtet sich nach der Hauptsprache von Quello auf diesem Server.'})


# Global Quello leaderboard.
TEXTS.update({'global_leaderboard_title': '🌍 Quello – globale Bestenliste', 'global_leaderboard_description': 'Ranglisten über alle Server hinweg, auf denen Quello verwendet wird.', 'global_leaderboard_creators': 'Fragenautoren', 'global_leaderboard_responders': 'QOTD-Teilnehmer', 'global_leaderboard_streaks': 'Aktuelle Serie', 'global_leaderboard_questions': 'Fragen', 'global_leaderboard_answers': 'Antworten', 'global_leaderboard_days': 'Tage', 'global_leaderboard_empty': 'Noch keine Einträge.', 'global_leaderboard_footer': 'Globale Statistiken aller Quello-Server', 'global_leaderboard_failed': '❌ Die globale Bestenliste konnte nicht geladen werden. Bitte versuche es später erneut.', 'global_leaderboard_help': '`/global_leaderboard` — Globale Quello-Ranglisten aller Server anzeigen.', 'qotd_daily_limit': 'Auf diesem Server wurde heute bereits ein QOTD veröffentlicht. Die nächste Veröffentlichung ist nach 00:00 UTC möglich.',
})

# Automatisches Verlassen bei Inaktivität (Servereinstellung; 0 = nie verlassen).
TEXTS.update({
 'inactivity_leave_label': 'Automatisches Verlassen bei Inaktivität',
 'inactivity_opt_never': 'Nie (auf diesem Server bleiben)',
 'inactivity_opt_1': '1 Monat',
 'inactivity_opt_3': '3 Monate',
 'inactivity_opt_6': '6 Monate',
 'inactivity_opt_12': '12 Monate',
 'inactivity_period_1': '1 Monat',
 'inactivity_period_3': '3 Monate',
 'inactivity_period_6': '6 Monate',
 'inactivity_period_12': '12 Monate',
 'inactivity_leave_reason': 'Quello wurde seit {period} nicht verwendet.',
    'inactivity_leave_announce': '⚡ Quello verlässt diesen Server wegen Inaktivität. Grund: {reason}',
    'inactivity_leave_owner_dm': 'Hallo! Quello hat deinen Server **{guild}** verlassen, da er inaktiv war. Grund: {reason}',
 'config_pick_inactivity': 'Inaktivitätszeitraum wählen',
})

# Erfolgsbrowser-Redesign (alphabetisches Dropdown + Detailkarte).
TEXTS.update({
 'achievement_select_placeholder': 'Erfolg auswählen…',
 'achievement_back_to_list': '← Zurück zu allen Erfolgen',
 'achievement_names_label': 'Alle Erfolge (A–Z)',
    'qotd_ai_prompt': 'You are the author of today\'s Question of the Day (QOTD) for a friendly Discord community.\n\nYour task: generate EXACTLY ONE original question per request — one that people will want to answer, joke about or discuss.\n\nTARGET COMPLEXITY: THOUGHT-PROVOKING, WITH MODERATE DEPTH\n\nThe question should require genuine thought, not just recall a preference or name something.\n\nA strong question should encourage at least one of these:\n- Weighing meaningful trade-offs between different choices.\n- Exploring the consequences of a decision or hypothetical scenario.\n- Examining a belief, assumption, or situation from different perspectives.\n- Making a difficult choice where neither option is obviously best.\n- Connecting an idea to its deeper implications.\n\nPrefer questions that invite reasoning, explanation, and debate rather than answers that can be given in one word.\n\nKeep the question concise and easy to understand.\nAim for one central dilemma or idea, with at most one closely related follow-up clause.\n\nDo not confuse complexity with length. A short question with an interesting dilemma is better than a long, complicated scenario.\n\nWHAT MAKES A GOOD QUESTION\n- One main idea; a person can answer briefly, but will want to explain more.\n- Natural wording — the way a friend would ask it in chat, not a filled-in template.\n- Several interesting answers and no single "correct" one; room for jokes and disagreement.\n- Understandable at first read, without specialist knowledge, suitable for a public chat.\n\nAVOID\n- Multi-part questions and long hypothetical chains of conditions.\n- Psychological probing, moralizing, or overly personal topics.\n- Banal templates and random absurdity with no interesting idea behind it.\n- Overused openers; use them rarely and only with a genuinely new idea.\n\nVARIETY\nRotate between everyday observations, dilemmas, playful comparisons, hypothetical scenarios, opinions about games, the internet and modern culture, and creative challenges. Do not reuse the same sentence structure twice in a row.\n\nRecent questions from this server (do not repeat their wording, ideas, concepts, plots, or mechanics):\n{recent}\n\nCATEGORY NOTE\nIf a QUESTION CATEGORY is specified below, keep the question inside that category\'s topic.\n\nINTERNAL QUALITY CHECK\nBefore answering, silently verify that the question has one central idea, is easy to understand, fits the category if given, and would encourage people in a busy Discord chat to explain their views and discuss. Replace anything banal, overloaded or confusing.\n\nOUTPUT FORMAT\nReturn EXACTLY ONE finished question. No introductions, headings, numbering, explanations, comments, multiple options or self-evaluation. Do not put the question in quotation marks.\n\nSchreibe die Frage auf Deutsch.',
})
