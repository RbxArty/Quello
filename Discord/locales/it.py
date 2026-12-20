# Copyright (c) 2026 Quello. All rights reserved.
from .en import TEXTS as EN

TEXTS = dict(EN)
TEXTS.update({
    'language_english': '🇬🇧 Inglese',
    'language_russian': '🇷🇺 Russo',
    'language_german': '🇩🇪 Tedesco',
    'language_french': '🇫🇷 Francese',
    'language_italian': '🇮🇹 Italiano',
    'german': '🇩🇪 Tedesco',
    'french': '🇫🇷 Francese',
    'italian': '🇮🇹 Italiano',
    'unknown': 'Sconosciuto',
    'not_found': 'Non trovato',
    'not_configured': 'Non configurato',
    'qotd_not_configured': '❌ QOTD non è ancora configurato. Il proprietario del server deve prima eseguire `/setup`.',
    'allowed_role_not_configured': '❌ Il ruolo di gestione QOTD non è configurato. Esegui prima `/setup`.',
    'no_permission_qotd': '❌ Non hai il permesso di usare questo comando.',
    'invalid_qotd_channel': '❌ Il canale QOTD selezionato non è un canale testuale.',
    'database_save_failed': '❌ Impossibile salvare il QOTD.',
    'send_forbidden': '❌ Non ho il permesso di inviare messaggi in questo canale.',
    'publish_failed': '❌ Impossibile pubblicare il QOTD.',
    'published': '✅ Domanda #{number} pubblicata in {channel}!',
    'suggested_by': '\n\nSuggerita da {user}',
    'counter_reset_failed': '❌ Impossibile azzerare il contatore QOTD.',
    'counter_reset_global': '✅ Il contatore QOTD condiviso tra tutte le lingue è stato azzerato.',
    'stats_title': '📊 Statistiche QOTD',
    'stats_description': 'Statistiche per **{guild}**',
    'english': '🇬🇧 Inglese',
    'russian': '🇷🇺 Russo',
    'total': '📚 Totale',
    'stat_total': 'Totale: **{value}**',
    'stat_this_month': 'Questo mese: **{value}**',
    'stat_current_counter': 'Numero QOTD attuale: **#{value}**',
    'stat_all_questions': 'Tutte le domande: **{value}**',
    'stat_this_week': 'Questa settimana: **{value}**',
    'history_title': '📚 Cronologia QOTD',
    'page_of': 'Pagina **{page}** di **{total}**',
    'history_empty': '📚 Non ci sono ancora QOTD nella cronologia.',
    'history_failed': '❌ Impossibile recuperare la cronologia QOTD.',
    'leaderboard_title': '🏆 Classifica QOTD',
    'leaderboard_title_en': '🏆 Classifica QOTD — Inglese',
    'leaderboard_title_ru': '🏆 Classifica QOTD — Russo',
    'leaderboard_failed': '❌ Impossibile recuperare la classifica.',
    'leaderboard_creators_title': '📝 Creatori QOTD',
    'leaderboard_responders_title': '💬 Partecipanti alle risposte',
    'leaderboard_creator_label': 'domande',
    'leaderboard_responder_label': 'risposte',
    'leaderboard_empty_creators': 'Non è stato ancora creato alcun QOTD.',
    'leaderboard_empty_responders': 'Non sono ancora state registrate risposte QOTD.',
    'field_language': '🌐 Lingua',
    'field_author': '👤 Autore',
    'field_qotd_id': '🆔 ID QOTD',
    'field_created': '📅 Creato',
    'field_channel': '📍 Canale',
    'field_message_id': '💬 ID messaggio',
    'field_message': '🔗 Messaggio',
    'jump_to_message': 'Vai al messaggio',
    'mention_role': '🏷️ Ruolo da menzionare',
    'allowed_role': '👤 Ruolo autorizzato',
    'qotd_channel': '📝 Canale QOTD',
    'announcement_channel': 'Canale annunci',
    'config_not_configured': '❌ QOTD non è ancora stato configurato.',
    'setup_saved': '✅ Impostazioni QOTD salvate!',
    'help_title': '🤖 Bot QOTD — Aiuto',
    'help_description': 'Ecco tutti i comandi disponibili:',
    'help_qotd': '📝 QOTD',
    'help_stats': '📊 Statistiche',
    'help_management': '⚙️ Gestione',
    'help_other': 'ℹ️ Altro',
    'dashboard': 'Dashboard',
    'terms': 'Termini di servizio',
    'privacy': 'Informativa sulla privacy',
    'footer': 'Bot QOTD • Quello',
    'setup_language_en': 'English',
    'setup_language_ru': 'Русский',
    'setup_language_de': 'Deutsch',
    'setup_language_fr': 'Français',
    'setup_language_it': 'Italiano',
    'config_bot_language': '🌐 Lingua del bot',
    'previous': 'Precedente',
    'next': 'Successivo',
    'refresh': 'Aggiorna',
    'buttons_owner': '❌ Questi pulsanti appartengono alla persona che ha aperto i log.',
    'audit_title': '🛡️ Registro di audit',
    'audit_entry': 'Voce di audit n. {id}',
    'audit_showing': 'Visualizzazione di **{start}–{end}** su **{total}** eventi di audit',
    'audit_empty': 'Non è stato ancora registrato alcun evento di audit.',
    'audit_empty_field': 'Registro di audit',
    'audit_page': 'Pagina {page}/{total} • Registro di audit',
    'audit_failed': '❌ Impossibile recuperare il registro di audit.',
    'audit_update_failed': '❌ Impossibile aggiornare il registro di audit.',
    'confirm_button': 'Conferma',
    'cancel_button': 'Annulla',
    'setup_confirm': '⚠️ Controlla le impostazioni QOTD e premi **Conferma** per salvarle:',
    'setup_cancelled': '❌ Configurazione annullata. Nessuna modifica è stata salvata. Esegui nuovamente `/setup`.',
    'reset_confirm': '⚠️ Azzerare il contatore QOTD? Questa azione non può essere annullata.',
    'reset_cancelled': 'Azzeramento annullato. Esegui di nuovo `/reset` se necessario.',
    'reset_logs_confirm': '⚠️ Eliminare tutti i log QOTD normali di questo server? Questa azione non può essere annullata.',
    'reset_logs_cancelled': 'Eliminazione dei log annullata. Esegui di nuovo `/reset_logs` se necessario.',
    'setting_on': 'Attivato',
    'setting_off': 'Disattivato',
    'me_title': 'Le tue statistiche QOTD',
    'me_description': 'Attività personale di {user}',
    'me_answers': 'Domande a cui hai risposto',
    'me_created': 'Domande create',
    'me_streak': 'Serie attuale',
    'me_streak_days': '{value} giorni',
    'week_question_title': 'Domanda della settimana',
    'week_question_responses': 'Partecipanti unici',
    'week_question_empty': 'Non sono stati pubblicati QOTD negli ultimi sette giorni.',
                        'achievement_catalog_title': 'Obiettivi Quello',
    'achievement_catalog_description': 'Gli obiettivi integrati si sbloccano automaticamente con risposte QOTD uniche e serie di partecipazione.',
    'achievement_unlocked_label': 'Sbloccati',
    'achievement_pending_label': 'Le condizioni non sono ancora configurate.',
    'achievement_disabled_label': 'Questa categoria è disattivata su questo server.',
    'achievement_unlocked': 'Sbloccato',
    'achievement_locked': 'Bloccato',
    'achievement_rarity_label': 'Rarità',
    'achievement_category_label': 'Categoria',
    'achievement_requirement_label': 'Requisito',
    'achievement_info_title': 'Obiettivo: {name}',
    'achievement_info_description': '{description}',
    'achievement_info_progress': 'Progressi: **{current}/{target}**',
    'achievement_settings_title': 'Impostazioni obiettivi',
    'achievement_settings_updated': 'Impostazioni obiettivi aggiornate.',
    'achievement_category_status': '{category}: **{status}**',
    'achievement_notifications_status': 'Notifiche di sblocco: **{status}**',
    'achievement_notifications_on': 'Attive',
    'achievement_notifications_off': 'Disattive',
    'achievement_enabled': 'Attivata',
    'achievement_disabled': 'Disattivata',
    'achievement_unlocked_dm': '🏆 Obiettivo sbloccato: **{name}** ({rarity})',
    'achievement_help_title': 'Obiettivi',
    'achievement_help_text': '`/achievements` — Sfoglia il catalogo\n`/my_achievements` — Visualizza obiettivi e progressi\n`/achievement_info` — Informazioni su un obiettivo\n`/achievement_leaderboard` — Classifica obiettivi del server\n`/achievement_settings` — Gestisci categorie e notifiche',
    'achievement_settings_invalid': 'Scegli una categoria con enabled oppure modifica notifications.',
    'achievement_failed': 'Impossibile caricare gli obiettivi. Riprova più tardi.',

    'link_achievements': 'Apri la pagina dei traguardi',

    'link_config': 'Apri la configurazione del server',

    'link_global_leaderboard': 'Classifiche globali',

    'link_leaderboard': 'Classifica del server',

    'link_stats': 'Statistiche del server',

    'link_suggestions': 'Suggerimenti QOTD',

    'force_leave_deny': 'Solo il proprietario del bot Quello può usare questo comando.',

    'force_leave_not_found': 'Quello non è membro di alcun server con questo ID.',

    'force_leave_no_channel': 'Il canale QOTD non è configurato — esco senza annuncio.',

    'force_leave_done': 'Annuncio inviato. Lascio **{guild}** ora.',


    'force_leave_announce': '⚡ Quello lascia questo server su richiesta del proprietario del bot Quello. Motivo: {reason}',
    'force_leave_owner_dm': 'Ciao! Quello ha lasciato il tuo server **{guild}** su richiesta del proprietario del bot Quello. Motivo: {reason}',
    'force_leave_channel_ok': 'Il motivo è stato pubblicato nel canale aggiornamenti della community.',
    'force_leave_owner_ok': 'Il motivo è stato inviato al proprietario del server in DM.',
    'force_leave_owner_fail': 'Impossibile inviare un DM al proprietario del server (i DM potrebbero essere chiusi).',

    'wipe_server_desc': 'Solo proprietario del server: cancella TUTTI i dati Quello di questo server (domande, risposte, log), tranne /setup',
    'wipe_all_desc': 'Solo creatore di Quello: cancella TUTTI i dati di tutti i server (tranne il loro /setup)',
    'wipe_denied': 'Solo il proprietario del server o il proprietario del bot Quello possono usare questo comando.',
    'wipe_denied_all': 'Solo il creatore di Quello può usare questo comando.',
    'wipe_confirm': '⚠️ **IRREVERSIBILE.** Verranno cancellati TUTTI i dati Quello di **{guild}**: domande, risposte, testi delle risposte, suggerimenti, log, contatori, inserimento Discovery e portale. La configurazione /setup (canale, ruoli, lingua) e la programmazione restano. Continuare? I log di audit non vengono mai cancellati.',
    'wipe_confirm_all': '⚠️ **IRREVERSIBILE.** Verranno cancellati TUTTI i dati Quello di OGNI server ({guilds}): domande, risposte, testi, suggerimenti, log, contatori, inserimenti, portali. Ogni server mantiene la sua configurazione /setup. Continuare? I log di audit non vengono mai cancellati. Anche i traguardi globali vengono cancellati.',
    'wipe_done': '🧹 Fatto. Dati di **{guild}** cancellati: {summary}',
    'wipe_done_all': '🧹 Fatto. {guilds} server cancellati. Totali: {summary}',
    'wipe_all_owner_dm': '🧹 Cancellazione di tutti i dati completata. Elaborati {guilds} server (config /setup conservate). Totali: {summary}',
    'undo_hint': 'Per annullare, esegui /undo_wipe {batch} entro 7 giorni.',
    'undo_wipe_desc': 'Solo creatore di Quello: ripristina un batch cancellato dal cestino di 7 giorni',
    'undo_wipe_invalid': 'L\'ID del batch deve essere un numero.',
    'undo_wipe_not_found': 'Il batch {batch} non è nel cestino (sconosciuto o più vecchio di 7 giorni).',
    'undo_wipe_available': 'Batch disponibili: {batches}',
    'undo_wipe_done': '✅ Batch {batch} ripristinato: {summary}',
    'weekly_summary': '📊 **Riepilogo settimanale** — QOTD pubblicati: **{qotds}**, risposte: **{answers}**.\nTop rispondenti della settimana:\n{top}',
    'weekly_summary_channel': 'Canale del riepilogo settimanale',
    'qotd_preview_title': 'Anteprima QOTD — niente è ancora pubblicato',
    'qotd_question_empty': 'Per favore scrivi una domanda.',
    'qotd_preview_question': 'Domanda',
    'qotd_preview_channel': 'Canale',
    'qotd_preview_ping': 'Ping',
    'qotd_preview_language': 'Lingua',
    'qotd_preview_category': 'Categoria',
    'qotd_preview_suggested': 'Proposto da',
    'qotd_preview_hint': 'Controlla tutto, modifica un parametro se serve, poi pubblica.',
    'qotd_confirm_publish': 'Pubblica',
    'qotd_preview_cancel': 'Annulla',
    'qotd_change_select': 'Cosa vuoi modificare?',
    'qotd_param_question': 'Domanda',
    'qotd_param_language': 'Lingua',
    'qotd_param_channel': 'Canale',
    'qotd_param_ping': 'Ping',
    'qotd_ping_none': 'Nessun ping',
    'qotd_ping_label_default': 'Come configurato',
    'qotd_ping_label_none': 'Nessun ping',
    'qotd_ping_label_everyone': '@everyone',
    'qotd_ping_label_here': '@here',
    'qotd_ping_label_role': 'Solo il ruolo di menzione',
    'qotd_preview_cancelled': 'Annullato — niente è stato pubblicato.',
    'qotd_preview_expired': 'Anteprima scaduta. Esegui di nuovo /qotd.',
    'weekly_top_line': '{place}. {name} — {answers} risposte',
    'weekly_top_none': 'Nessuno in classifica questa settimana.',
    'wipe_empty': 'Niente da cancellare — nessun dato trovato per questo server.',
    'wipe_cancelled': '❌ Cancellazione annullata. Nessuna modifica. Esegui di nuovo il comando.',
'category_help_title': 'Categorie QOTD',
'category_help': 'Usa `/qotd_category` per gestire le categorie del server. `/qotd` e `/random_qotd` accettano una categoria facoltativa. Se non viene scelta, `/random_qotd` seleziona una categoria casuale.',
'category_label': 'Categoria',
    'category_none': 'Nessuna categoria',
'category_list': '**Categorie QOTD**\n{categories}',
    'category_name_required': 'Inserisci il nome della categoria per questa azione.',
    'category_created': 'Categoria **{name}** creata.',
    'category_deleted': 'Categoria **{name}** eliminata. I QOTD esistenti restano, ma la loro categoria viene rimossa.',
    'category_not_found': 'Categoria non trovata. Categorie disponibili: {categories}',
    'category_invalid': 'Impossibile elaborare la categoria: {error}',
'random_qotd_success': '✨ QOTD casuale **#{number}** generato e pubblicato in **#{channel}**.',
    'random_qotd_failed': '❌ Quello non è riuscito a generare o pubblicare un QOTD casuale. Controlla la configurazione dell’API Groq e i permessi del bot nel canale.',
    'schedule_permission': '❌ Solo il proprietario del server, il Bot Owner o un membro con permessi di Amministratore può gestire Scheduled QOTD.',
    'schedule_enabled': 'Attivato',
    'schedule_disabled': 'Disattivato',
    'schedule_every_1': 'Ogni ora',
    'schedule_every_6': 'Ogni 6 ore',
    'schedule_every_12': 'Ogni 12 ore',
    'schedule_every_24': 'Ogni 24 ore',
})


# Additional translations for diagnostics, moderation, configuration and scheduling.
TEXTS.update({'qotd_title': '# QOTD {number}:',
 'not_configured_command_channel': 'Non configurato — usa il canale del comando',
 'maintenance_enabled': '🔧 La modalità manutenzione QOTD è stata attivata.',
 'maintenance_disabled': '✅ La modalità manutenzione QOTD è stata disattivata.',
 'lock_enabled': '🔒 La creazione di QOTD è stata bloccata.',
 'lock_disabled': '🔓 La creazione di QOTD è stata sbloccata.',
 'qotd_duplicate_interaction': 'Questa richiesta QOTD è già stata elaborata.',
 'qotd_maintenance': '🔧 QOTD è attualmente in manutenzione. Riprova più tardi.',
 'qotd_locked': '🔒 La creazione di QOTD è attualmente bloccata su questo server.',
 'diag_bot_connected': 'Bot connesso',
 'diag_target_channel': 'Canale di destinazione',
 'diag_view_channel': 'Visualizza canale',
 'diag_send_messages': 'Invia messaggi',
 'diag_text_channel': 'Canale testuale',
 'diag_create_threads': 'Crea thread pubblici',
 'diag_send_thread_messages': 'Invia messaggi nei thread',
 'diag_everyone_thread_replies': '@everyone può rispondere nei thread',
 'diag_everyone_thread_replies_denied': 'Negato per @everyone in questo canale',
 'diag_db_connection': 'Connessione al database',
 'diag_db_integrity': 'Integrità del database',
 'diag_sqlite_journal': 'Registro SQLite',
 'diag_audit_worker': 'Processo di audit',
 'diag_qotd_records': 'Record QOTD',
 'diag_audit_records': 'Record di audit',
 'diag_action_logs': 'Registri delle attività',
 'audit_filters_title': 'Filtri',
 'audit_filters': 'Stato: {status} · Nome: {name} · Utente: {user}',
 'diag_latest_backup': 'Ultimo backup del database',
 'diag_unlinked_threads': 'Thread QOTD in attesa di ripristino',
 'diag_version': 'Versione del bot',
 'diag_latency': 'Latenza: {value:.0f} ms',
 'diag_gateway_not_ready': 'Gateway non pronto',
 'diag_no_backup': 'Nessun backup disponibile',
 'diag_integrity_unavailable': 'Impossibile eseguire il controllo di integrità',
 'diagnostics_footer': 'Completato in {elapsed:.0f} ms',
 'diagnostics_refresh_failed': '❌ Impossibile aggiornare la diagnostica. Riprova.',
 'diag_check_ok': 'OK',
 'diag_check_unavailable': 'Non disponibile',
 'diag_pending': 'In attesa',
 'diag_worker_running': 'Processo in esecuzione',
 'diag_yes': 'Sì',
 'diag_no': 'No',
 'diagnostics_title': 'Diagnostica Quello',
 'diagnostics_description': 'Controlli di sistema per {channel}',
 'command_error': '❌ Si è verificato un errore durante l’esecuzione del comando.',
 'server_only': '❌ Questo comando può essere utilizzato solo in un server.',
 'admin_or_owner_only': '❌ Solo il proprietario del bot, il proprietario del server o un membro con il '
                        'permesso Amministratore di Discord può usare questo comando.',
 'owner_only': '❌ Solo il proprietario del server o del bot può usare questo comando.',
 'bot_not_configured': '❌ Il bot non è configurato. Esegui prima /setup.',
 'setup_required': '❌ Il bot non è ancora configurato su questo server. Esegui `/setup` oppure configuralo '
                   'dalla dashboard: <{url}>',
 'invalid_qotd_role': '❌ Il ruolo QOTD configurato non è stato trovato su questo server. Esegui di nuovo '
                      '`/setup`.',
 'thread_name': 'QOTD {number}',
 'delete_permission': '❌ Non hai il permesso di eliminare questo QOTD.',
 'edit_permission': '❌ Non hai il permesso di modificare questo QOTD.',
 'qotd_not_found_message': '❌ Non è stato trovato alcun QOTD per questo link al messaggio Discord.',
 'delete_db_failed': '❌ Impossibile eliminare il QOTD dal database.',
 'deleted': '✅ QOTD #{number} eliminato.',
 'deleted_message_failed': '⚠️ QOTD #{number} eliminato dal database, ma non è stato possibile eliminare il messaggio Discord e/o il thread.'
                           'messaggio Discord.',
 'no_saved_channel': '❌ Questo QOTD non ha un canale salvato.',
 'channel_not_found': '❌ Il canale QOTD non è stato trovato.',
 'message_not_found': '❌ Il messaggio Discord del QOTD non è stato trovato.',
 'message_access_denied': '❌ Non ho il permesso di accedere al messaggio QOTD.',
 'message_fetch_failed': '❌ Impossibile recuperare il messaggio QOTD.',
 'qotd_role_not_found': '❌ Il ruolo QOTD configurato non è stato trovato.',
 'message_edit_denied': '❌ Non ho il permesso di modificare il messaggio QOTD.',
 'message_no_longer_exists': '❌ Il messaggio QOTD non esiste più.',
 'message_edit_failed': '❌ Impossibile modificare il messaggio QOTD.',
 'database_update_failed': '❌ Il messaggio Discord è stato modificato, ma non è stato possibile aggiornare '
                           'il database.',
 'edited': '✅ QOTD #{number} modificato.',
 'logs_reset_failed': '❌ Impossibile reimpostare i registri QOTD.',
 'logs_reset': '✅ Eliminati {count} registri QOTD.',
 'stats_failed': '❌ Impossibile recuperare le statistiche QOTD.',
 'info_title': '📋 QOTD #{number}',
 'config_title': '⚙️ Configurazione QOTD',
 'config_description': 'Configurazione per **{guild}**',
 'invalid_announcement_channel': '❌ Il canale degli annunci deve appartenere a questo server.',
 'announcement_channel_permissions': '❌ Quello necessita dei permessi Visualizza canale, Invia messaggi e '
                                     'Incorpora link nel canale degli annunci.',
 'invalid_mention_role': '❌ ID del ruolo di menzione non valido per questo server.',
 'invalid_allowed_role': '❌ ID del ruolo autorizzato non valido per questo server.',
 'logs_title': '📋 Registri QOTD',
 'logs_showing': 'Visualizzazione di **{start}–{end}** su **{total}** registri',
 'logs_no_match': 'Nessun registro corrisponde ai filtri selezionati.',
 'filters': '🔎 Filtri',
 'filter_action': 'Azione: `{action}`',
 'filter_user': 'Utente: {user}',
 'filter_qotd': 'ID QOTD: `#{id}`',
 'action_all': 'Tutte le azioni',
 'action_create': 'Creato',
 'action_edit': 'Modificato',
 'action_delete': 'Eliminato',
 'action_reset': 'Contatore reimpostato',
 'action_config': 'Configurazione modificata',
 'log_create': 'QOTD creato',
 'log_edit': 'QOTD modificato',
 'log_delete': 'QOTD eliminato',
 'log_reset': 'Contatore reimpostato',
 'log_config': 'Configurazione modificata',
 'log_unknown': 'Sconosciuto',
 'log_qotd': '❓ QOTD: **#{number}**',
 'log_qotd_id': '❓ ID QOTD: `{id}`',
 'log_details': '📝 {details}',
 'log_time': '🕒 `{time}`',
 'logs_page': 'Pagina {page}/{total} • Registri QOTD',
 'logs_failed': '❌ Impossibile recuperare i registri QOTD.',
 'setup_language_en': 'Inglese',
 'logs_update_failed': '❌ Impossibile aggiornare i registri.',
 'confirm_buttons_owner': '❌ Questi pulsanti appartengono alla persona che ha eseguito il comando.',
 'confirm_timeout': '⌛ Tempo di conferma scaduto. Non è stata apportata alcuna modifica. Esegui di nuovo il '
                    'comando.',
 'confirm_action_failed': '❌ Si è verificato un errore durante l’applicazione delle modifiche. Esegui di '
                          'nuovo il comando.',
 'edit_cancelled': '❌ Modifica annullata. Nessuna modifica effettuata. Esegui di nuovo `/edit`.',
 'delete_cancelled': '❌ Eliminazione annullata. Nessuna modifica effettuata. Esegui di nuovo `/delete`.',
 'invalid_message_link': '❌ Link al messaggio Discord non valido. Usa il formato '
                         'https://discord.com/channels/server-id/channel-id/message-id.',
 'qotd_too_long': '❌ Il post QOTD generato supera il limite di 2.000 caratteri di Discord. Accorcia la '
                  'domanda o rimuovi le menzioni facoltative.',
 'suggestion_empty': 'Inserisci una domanda.',
 'suggestion_submit_failed': '❌ Impossibile salvare il suggerimento. Riprova.',
 'suggestions_empty': 'Non ci sono suggerimenti QOTD in attesa.',
 'suggestion_review_denied': '❌ Non hai il permesso di esaminare i suggerimenti.',
 'suggestion_author': 'Suggerito da',
 'suggestion_language': 'Lingua',
 'suggestion_approve_button': 'Approva',
 'suggestion_reject_button': 'Rifiuta',
 'suggestion_already_reviewed': 'Questo suggerimento è già stato esaminato.',
 'suggestion_rejected': 'Il suggerimento **#{id}** è stato rifiutato.\n**Motivo:** {reason}',
 'suggestion_publish_failed': '❌ Impossibile pubblicare il suggerimento. È stato reinserito nella coda.',
 'suggestion_approved_log': 'Il suggerimento #{id} è stato approvato e pubblicato.',
 'config_unsaved': '{count} modifica/e non salvata/e',
 'config_pick_role': 'Seleziona un ruolo…',
 'config_pick_channel': 'Seleziona un canale testuale…',
 'config_pick_language': 'Seleziona la lingua del bot…',
 'config_enable_button': 'Attiva',
 'config_disable_button': 'Disattiva',
 'config_clear_button': 'Cancella',
 'config_save_button': 'Salva modifiche',
 'config_discard_button': 'Annulla',
 'config_saved': '✅ Configurazione aggiornata.',
 'config_discarded': 'Modifiche annullate. Nessuna modifica effettuata.',
 'config_nothing_to_save': 'Non ci sono modifiche da salvare.',
 'config_save_failed': '❌ Impossibile salvare le modifiche. Esegui di nuovo `/config`.',
 'config_editor_expired': '⌛ L’editor di configurazione è scaduto. Le modifiche non salvate non sono state '
                          'applicate. Esegui di nuovo `/config`.',
 'suggestion_withdraw_button': 'Elimina il mio suggerimento',
 'suggestion_withdrawn': '🗑️ Il suggerimento **#{id}** è stato eliminato. Ora puoi inviarne uno nuovo.',
 'suggestion_withdraw_unavailable': 'Questo suggerimento non può più essere eliminato: è già in revisione o '
                                    'è stato esaminato.',
 'suggestion_reject_reason_label': 'Motivo del rifiuto',
 'suggestion_reject_reason_placeholder': 'L’autore riceverà questo motivo.',
 'suggestion_reason_invalid': '❌ Inserisci un motivo (almeno {min_length} caratteri). Il suggerimento è '
                              'ancora in coda.',
 'suggestion_dm_failed': 'ℹ️ Non è stato possibile inviare un messaggio privato all’autore (i suoi DM sono '
                         'chiusi).',
 'schedule_editor_title': 'Impostazioni QOTD programmati',
 'schedule_editor_status': 'Stato',
 'schedule_editor_time': 'Orario della prima pubblicazione',
 'schedule_editor_interval': 'Intervallo di ripetizione',
 'schedule_editor_timezone': 'Fuso orario',
 'schedule_editor_interval_value': 'Ogni {interval} ore',
 'schedule_editor_hint': 'Scegli le impostazioni da modificare, quindi salva o annulla le modifiche.',
 'schedule_editor_unsaved': 'Modifiche non salvate: {count}',
 'schedule_editor_enable': 'Attiva programmazione',
 'schedule_editor_disable': 'Disattiva programmazione',
 'schedule_editor_interval_placeholder': 'Scegli la frequenza',
 'schedule_editor_edit_time': 'Modifica orario e fuso orario',
 'schedule_editor_time_label': 'Orario della prima pubblicazione (HH:MM)',
    'schedule_time_applied': 'Orario applicato nell’editor.',
 'schedule_editor_timezone_label': 'Fuso orario IANA',
 'schedule_editor_modal_title': 'Modifica orario e fuso orario',
 'schedule_editor_saved': '✅ Impostazioni QOTD programmati salvate.',
 'schedule_editor_discarded': 'Modifiche annullate.',
 'schedule_editor_expired': 'L’editor della programmazione è scaduto. Esegui di nuovo `/schedule_config`.',
 'schedule_invalid': '❌ Impostazione di programmazione non valida: {error}',
 'setup_permission_denied': '❌ Solo il proprietario del server, il proprietario del bot o un membro con il '
                            'permesso Amministratore di Discord può usare /setup.',
 'dashboard': 'Dashboard',
 'setup_language_de': 'Tedesco',
 'setup_language_fr': 'Francese',
 'setup_language_it': 'Italiano'})

# Additional translations for help, moderation and schedule summaries.
TEXTS.update({'help_qotd': '📝 QOTD',
 'help_qotd_text': '`/qotd` — Crea una nuova domanda del giorno (usa la lingua del server e il canale QOTD '
                   'configurato)\n'
                   '`/random_qotd` — Genera e pubblica immediatamente un QOTD creato dall’IA\n'
                   '`/edit` — Modifica un QOTD esistente\n'
                   '`/delete` — Elimina un QOTD esistente\n'
                   '`/info` — Visualizza le informazioni di un QOTD',
 'help_stats_text': '`/stats` — Visualizza le statistiche QOTD di questo server\n'
                    '`/leaderboard` — Visualizza la classifica QOTD\n'
                    '`/history` — Visualizza la cronologia QOTD\n'
                    '`/me` — Visualizza le tue statistiche QOTD personali\n'
                    '`/question_week` — Visualizza il QOTD con più risposte di questa settimana',
 'help_management_text': '`/setup` — Configura i ruoli QOTD, un canale QOTD condiviso, la lingua del bot e '
                         'un canale annunci facoltativo; disponibile agli amministratori del server\n'
                         '`/schedule_qotds` — Configura QOTD generati dall’IA ogni 1, 6, 12 o 24 ore '
                         '(amministratori)\n'
                         '`/schedule_config` — Visualizza e modifica le impostazioni QOTD programmati con un '
                         'editor interattivo (amministratori)\n'
                         '`/config` — Visualizza e modifica le impostazioni QOTD\n'
                         '`/logs` — Visualizza i registri QOTD\n'
                         '`/audit_log` — Visualizza il registro dettagliato delle interazioni (solo '
                         'proprietari)\n'
                         '`/reset` — Reimposta il contatore QOTD (solo proprietari)\n'
                         '`/reset_logs` — Reimposta tutti i registri salvati (solo proprietari)\n'
                         '`/maintenance` — Attiva o disattiva la modalità manutenzione QOTD (solo '
                         'proprietari)\n'
                         '`/lock` — Blocca o sblocca la creazione di QOTD (solo proprietari)\n'
                         '`/diagnostics` — Controlla lo stato del bot, i permessi e il database (solo '
                         'proprietari)\n'
                         '`/suggest` — Invia un’idea QOTD alla moderazione\n'
                         '`/suggestions` — Esamina le idee in attesa (approva o rifiuta con una motivazione)\n`/qotd_category` — Visualizza, crea o elimina le categorie QOTD del server',
 'help_other_text': '`/help` — Mostra questo menu di aiuto',
 'log_detail_created': 'QOTD #{number} creato. ID del messaggio Discord: {message_id}. Domanda: {question}',
    'log_detail_reset_global': 'Azzerato il contatore QOTD condiviso tra tutte le lingue.',
 'log_detail_deleted': 'QOTD #{number} eliminato. ID del messaggio Discord: {message_id}. Domanda: '
                       '{question}. Messaggio Discord eliminato: {deleted}',
 'log_detail_edited': 'Domanda modificata da: {old_question} -> {question}. ID del messaggio Discord: '
                      '{message_id}',
 'edit_confirm': '⚠️ Conferma la modifica del QOTD #{number}:\n'
                 '\n'
                 '**Domanda precedente:**\n'
                 '> {old_question}\n'
                 '\n'
                 '**Nuova domanda:**\n'
                 '> {question}',
 'delete_confirm': '⚠️ Conferma l’eliminazione del QOTD #{number}. Verranno eliminati anche il messaggio e il relativo thread '
                   'Discord. Questa operazione non può essere annullata.\n'
                   '\n'
                   '> {question}',
 'log_detail_setup': 'Configurazione QOTD modificata:\n'
                     '👤 Ruolo da menzionare: {mention_role}\n'
                     '🛡️ Ruolo autorizzato: {allowed_role}\n'
                     '📝 Canale QOTD: {qotd_channel}\n'
                     '📢 Canale annunci: {announcement_channel}\n'
                     '🌐 Lingua del bot: {bot_language}\n'
                     '@everyone: {mention_everyone}\n'
                     '@here: {mention_here}',
 'suggestion_submitted': '✅ Il suggerimento **#{id}** è stato inviato ai moderatori per la revisione. '
                         'Nell’attesa, puoi eliminarlo con il pulsante qui sotto.',
 'suggestion_review_title': 'Suggerimento in attesa #{id}',
 'suggestion_approved': '✅ Il suggerimento **#{id}** è stato pubblicato come QOTD **#{number}** in '
                        '{channel}.',
 'config_editor_hint': 'Scegli un’impostazione qui sotto per modificarla. Nulla viene salvato finché non '
                       'premi **Salva modifiche**. Per smettere di menzionare un ruolo, scegli **Ruolo da '
                       'menzionare** e premi **Cancella**; @everyone e @here possono restare attivi anche '
                       'senza un ruolo.',
 'config_select_placeholder': 'Scegli un’impostazione da modificare…',
 'log_detail_config_edit': 'Configurazione QOTD modificata: {changes}',
 'suggestion_limit_reached': '❌ Hai già il suggerimento **#{id}** in attesa di revisione:\n'
                             '> {question}\n'
                             'Potrai inviarne uno nuovo dopo la revisione dei moderatori, oppure eliminare '
                             'questo con il pulsante qui sotto.',
 'suggestion_too_short': '❌ La domanda è troppo breve. Scrivi una domanda completa (almeno {min_length} '
                         'caratteri e due parole).',
 'suggestion_junk': '❌ Questo non sembra una vera domanda. Scrivi qualcosa di significativo.',
 'suggestion_review_footer': 'Suggerimento {current} di {total}',
 'suggestion_reject_modal_title': 'Rifiuta il suggerimento #{id}',
 'suggestion_dm_approved': '✅ Il tuo suggerimento **#{id}** su **{server}** è stato approvato e pubblicato '
                           'come QOTD **#{number}**.\n'
                           '{url}\n'
                           '\n'
                           '{question}',
 'suggestion_dm_rejected': '❌ Il tuo suggerimento **#{id}** su **{server}** è stato rifiutato.\n'
                           '**Motivo:** {reason}\n'
                           '\n'
                           '{question}\n'
                           '\n'
                           'Puoi inviare un nuovo suggerimento con `/suggest`.',
 'schedule_status': '**QOTD programmato**\n'
                    'Stato: {status}\n'
                    'Orario della prima pubblicazione: `{time}`\n'
                    'Intervallo: ogni {interval} ore\n'
                    'Fuso orario: `{timezone}`\n'
                    '\n'
                    'Usa `/schedule_qotds` con `enabled`, `time`, `timezone` o `interval` per aggiornarlo.',
 'schedule_editor_description': 'Controlla e modifica la pianificazione ricorrente dei QOTD per **{guild}**. '
                                'Le modifiche vengono applicate solo dopo il salvataggio.',
 'schedule_updated': 'QOTD programmato {status}.\n'
                     'Orario della prima pubblicazione: `{time}` · Ogni {interval} ore · Fuso orario: '
                     '`{timezone}`\n'
                     'La lingua della domanda segue l’impostazione della lingua principale di Quello per '
                     'questo server.'})

# Final shared labels.
TEXTS.update({'diag_no': 'No'})


# Global Quello leaderboard.
TEXTS.update({'global_leaderboard_title': '🌍 Classifica globale di Quello', 'global_leaderboard_description': 'Classifiche tra tutti i server che utilizzano Quello.', 'global_leaderboard_creators': 'Autori delle domande', 'global_leaderboard_responders': 'Partecipanti ai QOTD', 'global_leaderboard_streaks': 'Serie attuale', 'global_leaderboard_questions': 'domande', 'global_leaderboard_answers': 'risposte', 'global_leaderboard_days': 'giorni', 'global_leaderboard_empty': 'Ancora nessun risultato.', 'global_leaderboard_footer': 'Statistiche globali di tutti i server Quello', 'global_leaderboard_failed': '❌ Impossibile caricare la classifica globale. Riprova più tardi.', 'global_leaderboard_help': '`/global_leaderboard` — Mostra le classifiche globali di Quello tra tutti i server.', 'qotd_daily_limit': 'Oggi è già stato pubblicato un QOTD su questo server. La prossima pubblicazione sarà disponibile dopo le 00:00 UTC.',
})

# Uscita automatica per inattività (impostazione del server; 0 = non uscire mai).
TEXTS.update({
 'inactivity_leave_label': 'Uscita automatica per inattività',
 'inactivity_opt_never': 'Mai (resta su questo server)',
 'inactivity_opt_1': '1 mese',
 'inactivity_opt_3': '3 mesi',
 'inactivity_opt_6': '6 mesi',
 'inactivity_opt_12': '12 mesi',
 'inactivity_period_1': '1 mese',
 'inactivity_period_3': '3 mesi',
 'inactivity_period_6': '6 mesi',
 'inactivity_period_12': '12 mesi',
 'inactivity_leave_reason': 'Quello non è stato utilizzato per {period}.',
    'inactivity_leave_announce': '⚡ Quello sta lasciando questo server a causa dell’inattività. Motivo: {reason}',
    'inactivity_leave_owner_dm': 'Ciao! Quello ha lasciato il tuo server **{guild}** perché era inattivo. Motivo: {reason}',
 'config_pick_inactivity': 'Scegli il periodo di inattività',
})

# Redesign della vetrina dei traguardi (elenco alfabetico + scheda).
TEXTS.update({
 'achievement_select_placeholder': 'Scegli un traguardo…',
 'achievement_back_to_list': '← Torna a tutti i traguardi',
 'achievement_names_label': 'Tutti i traguardi (A–Z)',
    'qotd_ai_prompt': 'You are the author of today\'s Question of the Day (QOTD) for a friendly Discord community.\n\nYour task: generate EXACTLY ONE original question per request — one that people will want to answer, joke about or discuss.\n\nTARGET COMPLEXITY: THOUGHT-PROVOKING, WITH MODERATE DEPTH\n\nThe question should require genuine thought, not just recall a preference or name something.\n\nA strong question should encourage at least one of these:\n- Weighing meaningful trade-offs between different choices.\n- Exploring the consequences of a decision or hypothetical scenario.\n- Examining a belief, assumption, or situation from different perspectives.\n- Making a difficult choice where neither option is obviously best.\n- Connecting an idea to its deeper implications.\n\nPrefer questions that invite reasoning, explanation, and debate rather than answers that can be given in one word.\n\nKeep the question concise and easy to understand.\nAim for one central dilemma or idea, with at most one closely related follow-up clause.\n\nDo not confuse complexity with length. A short question with an interesting dilemma is better than a long, complicated scenario.\n\nWHAT MAKES A GOOD QUESTION\n- One main idea; a person can answer briefly, but will want to explain more.\n- Natural wording — the way a friend would ask it in chat, not a filled-in template.\n- Several interesting answers and no single "correct" one; room for jokes and disagreement.\n- Understandable at first read, without specialist knowledge, suitable for a public chat.\n\nAVOID\n- Multi-part questions and long hypothetical chains of conditions.\n- Psychological probing, moralizing, or overly personal topics.\n- Banal templates and random absurdity with no interesting idea behind it.\n- Overused openers; use them rarely and only with a genuinely new idea.\n\nVARIETY\nRotate between everyday observations, dilemmas, playful comparisons, hypothetical scenarios, opinions about games, the internet and modern culture, and creative challenges. Do not reuse the same sentence structure twice in a row.\n\nRecent questions from this server (do not repeat their wording, ideas, concepts, plots, or mechanics):\n{recent}\n\nCATEGORY NOTE\nIf a QUESTION CATEGORY is specified below, keep the question inside that category\'s topic.\n\nINTERNAL QUALITY CHECK\nBefore answering, silently verify that the question has one central idea, is easy to understand, fits the category if given, and would encourage people in a busy Discord chat to explain their views and discuss. Replace anything banal, overloaded or confusing.\n\nOUTPUT FORMAT\nReturn EXACTLY ONE finished question. No introductions, headings, numbering, explanations, comments, multiple options or self-evaluation. Do not put the question in quotation marks.\n\nScrivi la domanda in italiano.',
})
