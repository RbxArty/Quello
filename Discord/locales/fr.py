# Copyright (c) 2026 Quello. All rights reserved.
from .en import TEXTS as EN

TEXTS = dict(EN)
TEXTS.update({
    'language_english': '🇬🇧 Anglais',
    'language_russian': '🇷🇺 Russe',
    'language_german': '🇩🇪 Allemand',
    'language_french': '🇫🇷 Français',
    'language_italian': '🇮🇹 Italien',
    'german': '🇩🇪 Allemand',
    'french': '🇫🇷 Français',
    'italian': '🇮🇹 Italien',
    'unknown': 'Inconnu',
    'not_found': 'Introuvable',
    'not_configured': 'Non configuré',
    'qotd_not_configured': '❌ QOTD n’est pas encore configuré. Le propriétaire du serveur doit d’abord utiliser `/setup`.',
    'allowed_role_not_configured': '❌ Le rôle de gestion QOTD n’est pas configuré. Veuillez d’abord utiliser `/setup`.',
    'no_permission_qotd': '❌ Vous n’avez pas l’autorisation d’utiliser cette commande.',
    'invalid_qotd_channel': '❌ Le salon QOTD sélectionné n’est pas un salon textuel.',
    'database_save_failed': '❌ Impossible d’enregistrer le QOTD.',
    'send_forbidden': '❌ Je n’ai pas l’autorisation d’envoyer des messages dans ce salon.',
    'publish_failed': '❌ Impossible de publier le QOTD.',
    'published': '✅ Question #{number} publiée dans {channel} !',
    'suggested_by': '\n\nProposé par {user}',
    'counter_reset_failed': '❌ Impossible de réinitialiser le compteur QOTD.',
    'counter_reset_global': '✅ Le compteur QOTD commun à toutes les langues a été réinitialisé.',
    'stats_title': '📊 Statistiques QOTD',
    'stats_description': 'Statistiques pour **{guild}**',
    'english': '🇬🇧 Anglais',
    'russian': '🇷🇺 Russe',
    'total': '📚 Total',
    'stat_total': 'Total : **{value}**',
    'stat_this_month': 'Ce mois-ci : **{value}**',
    'stat_current_counter': 'Numéro QOTD actuel : **#{value}**',
    'stat_all_questions': 'Toutes les questions : **{value}**',
    'stat_this_week': 'Cette semaine : **{value}**',
    'history_title': '📚 Historique QOTD',
    'page_of': 'Page **{page}** sur **{total}**',
    'history_empty': '📚 Aucun QOTD dans l’historique pour le moment.',
    'history_failed': '❌ Impossible de récupérer l’historique QOTD.',
    'leaderboard_title': '🏆 Classement QOTD',
    'leaderboard_title_en': '🏆 Classement QOTD — Anglais',
    'leaderboard_title_ru': '🏆 Classement QOTD — Russe',
    'leaderboard_failed': '❌ Impossible de récupérer le classement.',
    'leaderboard_creators_title': '📝 Créateurs de QOTD',
    'leaderboard_responders_title': '💬 Participants aux réponses',
    'leaderboard_creator_label': 'questions',
    'leaderboard_responder_label': 'réponses',
    'leaderboard_empty_creators': 'Aucun QOTD n’a encore été créé.',
    'leaderboard_empty_responders': 'Aucune réponse QOTD n’a encore été enregistrée.',
    'field_language': '🌐 Langue',
    'field_author': '👤 Auteur',
    'field_qotd_id': '🆔 ID QOTD',
    'field_created': '📅 Créé le',
    'field_channel': '📍 Salon',
    'field_message_id': '💬 ID du message',
    'field_message': '🔗 Message',
    'jump_to_message': 'Accéder au message',
    'mention_role': '🏷️ Rôle à mentionner',
    'allowed_role': '👤 Rôle autorisé',
    'qotd_channel': '📝 Salon QOTD',
    'announcement_channel': 'Salon des annonces',
    'config_not_configured': '❌ QOTD n’a pas encore été configuré.',
    'setup_saved': '✅ Paramètres QOTD enregistrés !',
    'help_title': '🤖 Bot QOTD — Aide',
    'help_description': 'Voici toutes les commandes disponibles :',
    'help_qotd': '📝 QOTD',
    'help_stats': '📊 Statistiques',
    'help_management': '⚙️ Gestion',
    'help_other': 'ℹ️ Autres',
    'dashboard': 'Dashboard',
    'terms': 'Conditions d’utilisation',
    'privacy': 'Politique de confidentialité',
    'footer': 'Bot QOTD • Quello',
    'setup_language_en': 'English',
    'setup_language_ru': 'Русский',
    'setup_language_de': 'Deutsch',
    'setup_language_fr': 'Français',
    'setup_language_it': 'Italiano',
    'config_bot_language': '🌐 Langue du bot',
    'previous': 'Précédent',
    'next': 'Suivant',
    'refresh': 'Actualiser',
    'buttons_owner': '❌ Ces boutons appartiennent à la personne qui a ouvert les journaux.',
    'audit_title': '🛡️ Journal d’audit',
    'audit_entry': 'Entrée d’audit n° {id}',
    'audit_showing': 'Affichage de **{start}–{end}** sur **{total}** événements d’audit',
    'audit_empty': 'Aucun événement d’audit n’a encore été enregistré.',
    'audit_empty_field': 'Journal d’audit',
    'audit_page': 'Page {page}/{total} • Journal d’audit',
    'audit_failed': '❌ Impossible de récupérer le journal d’audit.',
    'audit_update_failed': '❌ Impossible de mettre à jour le journal d’audit.',
    'confirm_button': 'Confirmer',
    'cancel_button': 'Annuler',
    'setup_confirm': '⚠️ Vérifiez les paramètres QOTD puis appuyez sur **Confirmer** pour les enregistrer :',
    'setup_cancelled': '❌ Configuration annulée. Aucun changement n’a été effectué. Relancez `/setup`.',
    'reset_confirm': '⚠️ Réinitialiser le compteur QOTD ? Cette action est irréversible.',
    'reset_cancelled': 'Réinitialisation annulée. Relancez `/reset` si nécessaire.',
    'reset_logs_confirm': '⚠️ Supprimer tous les journaux QOTD normaux de ce serveur ? Cette action est irréversible.',
    'reset_logs_cancelled': 'Suppression des journaux annulée. Relancez `/reset_logs` si nécessaire.',
    'setting_on': 'Activé',
    'setting_off': 'Désactivé',
    'me_title': 'Vos statistiques QOTD',
    'me_description': 'Activité personnelle de {user}',
    'me_answers': 'Questions auxquelles vous avez répondu',
    'me_created': 'Questions créées',
    'me_streak': 'Série actuelle',
    'me_streak_days': '{value} jours',
    'week_question_title': 'Question de la semaine',
    'week_question_responses': 'Participants uniques',
    'week_question_empty': 'Aucun QOTD n’a été publié au cours des sept derniers jours.',
                        'achievement_catalog_title': 'Succès Quello',
    'achievement_catalog_description': 'Les succès intégrés sont débloqués automatiquement grâce aux réponses uniques aux QOTD et aux séries de participation.',
    'achievement_unlocked_label': 'Débloqués',
    'achievement_pending_label': 'Les conditions ne sont pas encore configurées.',
    'achievement_disabled_label': 'Cette catégorie est désactivée sur ce serveur.',
    'achievement_unlocked': 'Débloqué',
    'achievement_locked': 'Verrouillé',
    'achievement_rarity_label': 'Rareté',
    'achievement_category_label': 'Catégorie',
    'achievement_requirement_label': 'Condition',
    'achievement_info_title': 'Succès : {name}',
    'achievement_info_description': '{description}',
    'achievement_info_progress': 'Progression : **{current}/{target}**',
    'achievement_settings_title': 'Paramètres des succès',
    'achievement_settings_updated': 'Paramètres des succès mis à jour.',
    'achievement_category_status': '{category} : **{status}**',
    'achievement_notifications_status': 'Notifications de déblocage : **{status}**',
    'achievement_notifications_on': 'Activées',
    'achievement_notifications_off': 'Désactivées',
    'achievement_enabled': 'Activée',
    'achievement_disabled': 'Désactivée',
    'achievement_unlocked_dm': '🏆 Succès débloqué : **{name}** ({rarity})',
    'achievement_help_title': 'Succès',
    'achievement_help_text': '`/achievements` — Parcourir le catalogue\n`/my_achievements` — Voir tes succès et ta progression\n`/achievement_info` — Informations sur un succès\n`/achievement_leaderboard` — Classement des succès du serveur\n`/achievement_settings` — Gérer les catégories et notifications',
    'achievement_settings_invalid': 'Choisis une catégorie avec enabled, ou modifie notifications.',
    'achievement_failed': 'Impossible de charger les succès. Réessaie plus tard.',

    'link_achievements': 'Ouvrir la page des succès',

    'link_config': 'Ouvrir la config du serveur',

    'link_global_leaderboard': 'Classements mondiaux',

    'link_leaderboard': 'Classement du serveur',

    'link_stats': 'Statistiques du serveur',

    'link_suggestions': 'Suggestions QOTD',

    'force_leave_deny': 'Seul le propriétaire du bot Quello peut utiliser cette commande.',

    'force_leave_not_found': 'Quello n\'est membre d\'aucun serveur avec cet identifiant.',

    'force_leave_no_channel': 'Le salon QOTD n\'est pas configuré — sortie sans annonce.',

    'force_leave_done': 'Quello a quitté **{guild}**.',


    'force_leave_announce': '⚡ Quello quitte ce serveur à la demande du propriétaire du bot Quello. Raison : {reason}',
    'force_leave_owner_dm': 'Bonjour ! Quello a quitté votre serveur **{guild}** à la demande du propriétaire du bot Quello. Raison : {reason}',
    'force_leave_channel_ok': 'La raison a été publiée dans le salon des mises à jour de communauté.',
    'force_leave_owner_ok': 'La raison a été envoyée au propriétaire du serveur en MP.',
    'force_leave_owner_fail': 'Impossible d’envoyer un MP au propriétaire du serveur (MP peut-être fermés).',

    'wipe_server_desc': 'Propriétaire du serveur uniquement : efface TOUTES les données Quello de ce serveur (questions, réponses, journaux), sauf /setup',
    'wipe_all_desc': 'Créateur de Quello uniquement : efface TOUTES les données de tous les serveurs (hors /setup)',
    'wipe_denied': 'Seuls le propriétaire du serveur ou le propriétaire du bot Quello peuvent utiliser cette commande.',
    'wipe_denied_all': 'Seul le créateur de Quello peut utiliser cette commande.',
    'wipe_confirm': '⚠️ **IRRÉVERSIBLE.** Toutes les données Quello de **{guild}** seront effacées : questions, réponses, textes des réponses, suggestions, journaux, compteurs, fiche Discovery et portail. La configuration /setup (salon, rôles, langue) et la planification restent. Continuer ? Les journaux d\'audit ne sont jamais effacés.',
    'wipe_confirm_all': '⚠️ **IRRÉVERSIBLE.** Toutes les données Quello de CHAQUE serveur ({guilds}) seront effacées : questions, réponses, textes, suggestions, journaux, compteurs, fiches, portails. Chaque serveur garde sa configuration /setup. Continuer ? Les journaux d\'audit ne sont jamais effacés. Même les succès globaux sont effacés.',
    'wipe_done': '🧹 Terminé. Données de **{guild}** effacées : {summary}',
    'wipe_done_all': '🧹 Terminé. {guilds} serveur(s) effacé(s). Totaux : {summary}',
    'wipe_all_owner_dm': '🧹 Effacement de toutes les données terminé. {guilds} serveur(s) traité(s) (configs /setup conservées). Totaux : {summary}',
    'undo_hint': 'Pour annuler, exécutez /undo_wipe {batch} sous 7 jours.',
    'undo_wipe_desc': 'Créateur de Quello uniquement : restaurer un lot effacé depuis la corbeille de 7 jours',
    'undo_wipe_invalid': 'L\'ID de lot doit être un nombre.',
    'undo_wipe_not_found': 'Le lot {batch} n\'est pas dans la corbeille (inconnu ou de plus de 7 jours).',
    'undo_wipe_available': 'Lots disponibles : {batches}',
    'undo_wipe_done': '✅ Lot {batch} restauré : {summary}',
    'weekly_summary': '📊 **Récap hebdo** — QOTD publiés : **{qotds}**, réponses : **{answers}**.\nTop répondeurs de la semaine :\n{top}',
    'weekly_summary_channel': 'Canal du récap hebdo',
    'qotd_preview_title': 'Aperçu du QOTD — rien n\'a encore été publié',
    'qotd_question_empty': 'Veuillez écrire une question.',
    'qotd_preview_question': 'Question',
    'qotd_preview_channel': 'Salon',
    'qotd_preview_ping': 'Ping',
    'qotd_preview_language': 'Langue',
    'qotd_preview_category': 'Catégorie',
    'qotd_preview_suggested': 'Proposé par',
    'qotd_preview_hint': 'Vérifiez tout, modifiez un paramètre au besoin, puis publiez.',
    'qotd_confirm_publish': 'Publier',
    'qotd_preview_cancel': 'Annuler',
    'qotd_change_select': 'Que voulez-vous modifier ?',
    'qotd_param_question': 'Question',
    'qotd_param_language': 'Langue',
    'qotd_param_channel': 'Salon',
    'qotd_param_ping': 'Ping',
    'qotd_ping_none': 'Aucun ping',
    'qotd_ping_label_default': 'Comme configuré',
    'qotd_ping_label_none': 'Aucun ping',
    'qotd_ping_label_everyone': '@everyone',
    'qotd_ping_label_here': '@here',
    'qotd_ping_label_role': 'Seulement le rôle de mention',
    'qotd_preview_cancelled': 'Annulé — rien n\'a été publié.',
    'qotd_preview_expired': 'Aperçu expiré. Relancez /qotd.',
    'weekly_top_line': '{place}. {name} — {answers} réponses',
    'weekly_top_none': 'Personne au classement cette semaine.',
    'wipe_empty': 'Rien à effacer — aucune donnée trouvée pour ce serveur.',
    'wipe_cancelled': '❌ Effacement annulé. Rien n\'a été modifié. Relancez la commande.',
'category_help_title': 'Catégories QOTD',
'category_help': 'Utilise `/qotd_category` pour gérer les catégories du serveur. `/qotd` et `/random_qotd` acceptent une catégorie facultative. Sans sélection, `/random_qotd` choisit une catégorie au hasard.',
'category_label': 'Catégorie',
    'category_none': 'Aucune catégorie',
'category_list': '**Catégories QOTD**\n{categories}',
    'category_name_required': 'Indique un nom de catégorie pour cette action.',
    'category_created': 'La catégorie **{name}** a été créée.',
    'category_deleted': 'La catégorie **{name}** a été supprimée. Les QOTD existants sont conservés, mais leur catégorie est effacée.',
    'category_not_found': 'Catégorie introuvable. Catégories disponibles : {categories}',
    'category_invalid': 'Impossible de traiter la catégorie : {error}',
'random_qotd_success': '✨ QOTD aléatoire **#{number}** généré et publié dans **#{channel}**.',
    'random_qotd_failed': '❌ Quello n’a pas pu générer ou publier un QOTD aléatoire. Vérifiez la configuration de l’API Groq et les autorisations du bot dans le salon.',
    'schedule_permission': '❌ Seuls le propriétaire du serveur, le Bot Owner ou un membre disposant des droits Administrateur peuvent gérer Scheduled QOTD.',
    'schedule_enabled': 'Activé',
    'schedule_disabled': 'Désactivé',
    'schedule_every_1': 'Toutes les heures',
    'schedule_every_6': 'Toutes les 6 heures',
    'schedule_every_12': 'Toutes les 12 heures',
    'schedule_every_24': 'Toutes les 24 heures',
})


# Additional translations for diagnostics, moderation, configuration and scheduling.
TEXTS.update({'qotd_title': '# QOTD {number} :',
 'not_configured_command_channel': 'Non configuré — utilise le salon de la commande',
 'maintenance_enabled': '🔧 Le mode maintenance QOTD a été activé.',
 'maintenance_disabled': '✅ Le mode maintenance QOTD a été désactivé.',
 'lock_enabled': '🔒 La création de QOTD a été verrouillée.',
 'lock_disabled': '🔓 La création de QOTD a été déverrouillée.',
 'qotd_duplicate_interaction': 'Cette demande QOTD a déjà été traitée.',
 'qotd_maintenance': '🔧 QOTD est actuellement en maintenance. Réessaie plus tard.',
 'qotd_locked': '🔒 La création de QOTD est actuellement verrouillée sur ce serveur.',
 'diag_bot_connected': 'Bot connecté',
 'diag_target_channel': 'Salon cible',
 'diag_view_channel': 'Voir le salon',
 'diag_send_messages': 'Envoyer des messages',
 'diag_text_channel': 'Salon textuel',
 'diag_create_threads': 'Créer des fils publics',
 'diag_send_thread_messages': 'Envoyer des messages dans les fils',
 'diag_everyone_thread_replies': '@everyone peut répondre dans les fils',
 'diag_everyone_thread_replies_denied': 'Refusé pour @everyone dans ce salon',
 'diag_db_connection': 'Connexion à la base de données',
 'diag_db_integrity': 'Intégrité de la base de données',
 'diag_sqlite_journal': 'Journal SQLite',
 'diag_audit_worker': 'Processus d’audit',
 'diag_qotd_records': 'Enregistrements QOTD',
 'diag_audit_records': 'Enregistrements d’audit',
 'diag_action_logs': 'Journaux d’activité',
 'audit_filters_title': 'Filtres',
 'audit_filters': 'Statut : {status} · Nom : {name} · Utilisateur : {user}',
 'diag_latest_backup': 'Dernière sauvegarde de la base de données',
 'diag_unlinked_threads': 'Fils QOTD en attente de récupération',
 'diag_version': 'Version du bot',
 'diag_latency': 'Latence : {value:.0f} ms',
 'diag_gateway_not_ready': 'La passerelle n’est pas prête',
 'diag_no_backup': 'Aucune sauvegarde pour le moment',
 'diag_integrity_unavailable': 'Impossible d’effectuer le contrôle d’intégrité',
 'diagnostics_footer': 'Terminé en {elapsed:.0f} ms',
 'diagnostics_refresh_failed': '❌ Impossible d’actualiser les diagnostics. Réessaie.',
 'diag_check_ok': 'OK',
 'diag_check_unavailable': 'Indisponible',
 'diag_pending': 'En attente',
 'diag_worker_running': 'Processus en cours',
 'diag_yes': 'Oui',
 'diag_no': 'Non',
 'diagnostics_title': 'Diagnostics Quello',
 'diagnostics_description': 'Vérifications système pour {channel}',
 'command_error': '❌ Une erreur est survenue lors de l’exécution de la commande.',
 'server_only': '❌ Cette commande ne peut être utilisée que sur un serveur.',
 'admin_or_owner_only': '❌ Seul le propriétaire du bot, le propriétaire du serveur ou un membre disposant '
                        'des permissions Administrateur Discord peut utiliser cette commande.',
 'owner_only': '❌ Seul le propriétaire du serveur ou du bot peut utiliser cette commande.',
 'bot_not_configured': '❌ Le bot n’est pas configuré. Utilise d’abord /setup.',
 'setup_required': '❌ Le bot n’a pas encore été configuré sur ce serveur. Utilise `/setup` ou configure-le '
                   'depuis le tableau de bord : <{url}>',
 'invalid_qotd_role': '❌ Le rôle QOTD configuré est introuvable sur ce serveur. Relance `/setup`.',
 'thread_name': 'QOTD {number}',
 'delete_permission': '❌ Tu n’as pas l’autorisation de supprimer ce QOTD.',
 'edit_permission': '❌ Tu n’as pas l’autorisation de modifier ce QOTD.',
 'qotd_not_found_message': '❌ Aucun QOTD ne correspond à ce lien de message Discord.',
 'delete_db_failed': '❌ Impossible de supprimer le QOTD de la base de données.',
 'deleted': '✅ Le QOTD #{number} a été supprimé.',
 'deleted_message_failed': '⚠️ Le QOTD #{number} a été supprimé de la base de données, mais le message et/ou le fil de discussion '
                           'Discord n’a pas pu être supprimé.',
 'no_saved_channel': '❌ Aucun salon n’est enregistré pour ce QOTD.',
 'channel_not_found': '❌ Le salon QOTD est introuvable.',
 'message_not_found': '❌ Le message Discord du QOTD est introuvable.',
 'message_access_denied': '❌ Je n’ai pas l’autorisation d’accéder au message QOTD.',
 'message_fetch_failed': '❌ Impossible de récupérer le message QOTD.',
 'qotd_role_not_found': '❌ Le rôle QOTD configuré est introuvable.',
 'message_edit_denied': '❌ Je n’ai pas l’autorisation de modifier le message QOTD.',
 'message_no_longer_exists': '❌ Le message QOTD n’existe plus.',
 'message_edit_failed': '❌ Impossible de modifier le message QOTD.',
 'database_update_failed': '❌ Le message Discord a été modifié, mais la base de données n’a pas pu être mise '
                           'à jour.',
 'edited': '✅ Le QOTD #{number} a été modifié.',
 'logs_reset_failed': '❌ Impossible de réinitialiser les journaux QOTD.',
 'logs_reset': '✅ {count} journaux QOTD supprimés.',
 'stats_failed': '❌ Impossible de récupérer les statistiques QOTD.',
 'info_title': '📋 QOTD #{number}',
 'config_title': '⚙️ Configuration QOTD',
 'config_description': 'Configuration de **{guild}**',
 'invalid_announcement_channel': '❌ Le salon d’annonce doit appartenir à ce serveur.',
 'announcement_channel_permissions': '❌ Quello a besoin des permissions Voir le salon, Envoyer des messages '
                                     'et Intégrer des liens dans le salon d’annonce.',
 'invalid_mention_role': '❌ ID du rôle de mention invalide pour ce serveur.',
 'invalid_allowed_role': '❌ ID du rôle autorisé invalide pour ce serveur.',
 'logs_title': '📋 Journaux QOTD',
 'logs_showing': 'Affichage de **{start}–{end}** sur **{total}** journaux',
 'logs_no_match': 'Aucun journal ne correspond aux filtres sélectionnés.',
 'filters': '🔎 Filtres',
 'filter_action': 'Action : `{action}`',
 'filter_user': 'Utilisateur : {user}',
 'filter_qotd': 'ID QOTD : `#{id}`',
 'action_all': 'Toutes les actions',
 'action_create': 'Créé',
 'action_edit': 'Modifié',
 'action_delete': 'Supprimé',
 'action_reset': 'Compteur réinitialisé',
 'action_config': 'Configuration modifiée',
 'log_create': 'QOTD créé',
 'log_edit': 'QOTD modifié',
 'log_delete': 'QOTD supprimé',
 'log_reset': 'Compteur réinitialisé',
 'log_config': 'Configuration modifiée',
 'log_unknown': 'Inconnu',
 'log_qotd': '❓ QOTD : **#{number}**',
 'log_qotd_id': '❓ ID QOTD : `{id}`',
 'log_details': '📝 {details}',
 'log_time': '🕒 `{time}`',
 'logs_page': 'Page {page}/{total} • Journaux QOTD',
 'logs_failed': '❌ Impossible de récupérer les journaux QOTD.',
 'setup_language_en': 'Anglais',
 'logs_update_failed': '❌ Impossible de mettre à jour les journaux.',
 'confirm_buttons_owner': '❌ Ces boutons appartiennent à la personne qui a lancé la commande.',
 'confirm_timeout': '⌛ Délai de confirmation dépassé. Aucun changement effectué. Relance la commande.',
 'confirm_action_failed': '❌ Une erreur est survenue lors de l’application des changements. Relance la '
                          'commande.',
 'edit_cancelled': '❌ Modification annulée. Aucun changement effectué. Relance `/edit`.',
 'delete_cancelled': '❌ Suppression annulée. Aucun changement effectué. Relance `/delete`.',
 'invalid_message_link': '❌ Lien de message Discord invalide. Utilise le format '
                         'https://discord.com/channels/server-id/channel-id/message-id.',
 'qotd_too_long': '❌ Le message QOTD dépasse la limite de 2 000 caractères de Discord. Raccourcis la '
                  'question ou retire les mentions facultatives.',
 'suggestion_empty': 'Saisis une question.',
 'suggestion_submit_failed': '❌ Impossible d’enregistrer ta suggestion. Réessaie.',
 'suggestions_empty': 'Aucune suggestion QOTD en attente.',
 'suggestion_review_denied': '❌ Tu n’as pas l’autorisation d’examiner les suggestions.',
 'suggestion_author': 'Proposé par',
 'suggestion_language': 'Langue',
 'suggestion_approve_button': 'Approuver',
 'suggestion_reject_button': 'Refuser',
 'suggestion_already_reviewed': 'Cette suggestion a déjà été examinée.',
 'suggestion_rejected': 'La suggestion **#{id}** a été refusée.\n**Motif :** {reason}',
 'suggestion_publish_failed': '❌ Impossible de publier cette suggestion. Elle a été replacée dans la file '
                              'd’attente.',
 'suggestion_approved_log': 'La suggestion #{id} a été approuvée et publiée.',
 'config_unsaved': '{count} modification(s) non enregistrée(s)',
 'config_pick_role': 'Sélectionne un rôle…',
 'config_pick_channel': 'Sélectionne un salon textuel…',
 'config_pick_language': 'Sélectionne la langue du bot…',
 'config_enable_button': 'Activer',
 'config_disable_button': 'Désactiver',
 'config_clear_button': 'Effacer',
 'config_save_button': 'Enregistrer les modifications',
 'config_discard_button': 'Annuler',
 'config_saved': '✅ Configuration mise à jour.',
 'config_discarded': 'Modifications annulées. Aucun changement effectué.',
 'config_nothing_to_save': 'Aucune modification à enregistrer pour le moment.',
 'config_save_failed': '❌ Impossible d’enregistrer les modifications. Relance `/config`.',
 'config_editor_expired': '⌛ L’éditeur de configuration a expiré. Les modifications non enregistrées n’ont '
                          'pas été appliquées. Relance `/config`.',
 'suggestion_withdraw_button': 'Supprimer ma suggestion',
 'suggestion_withdrawn': '🗑️ La suggestion **#{id}** a été supprimée. Tu peux en envoyer une nouvelle.',
 'suggestion_withdraw_unavailable': 'Cette suggestion ne peut plus être supprimée : elle est en cours '
                                    'd’examen ou a déjà été examinée.',
 'suggestion_reject_reason_label': 'Motif du refus',
 'suggestion_reject_reason_placeholder': 'L’auteur recevra ce motif.',
 'suggestion_reason_invalid': '❌ Saisis un motif (au moins {min_length} caractères). La suggestion reste '
                              'dans la file d’attente.',
 'suggestion_dm_failed': 'ℹ️ Impossible d’envoyer un message privé à l’auteur (ses messages privés sont '
                         'fermés).',
 'schedule_editor_title': 'Paramètres des QOTD programmés',
 'schedule_editor_status': 'Statut',
 'schedule_editor_time': 'Heure de première publication',
 'schedule_editor_interval': 'Intervalle de répétition',
 'schedule_editor_timezone': 'Fuseau horaire',
 'schedule_editor_interval_value': 'Toutes les {interval} heures',
 'schedule_editor_hint': 'Choisis les paramètres à modifier, puis enregistre ou annule les changements.',
 'schedule_editor_unsaved': 'Modifications non enregistrées : {count}',
 'schedule_editor_enable': 'Activer la programmation',
 'schedule_editor_disable': 'Désactiver la programmation',
 'schedule_editor_interval_placeholder': 'Choisir la fréquence',
 'schedule_editor_edit_time': 'Modifier l’heure et le fuseau horaire',
 'schedule_editor_time_label': 'Heure de première publication (HH:MM)',
    'schedule_time_applied': 'Heure appliquée dans l\'éditeur.',
 'schedule_editor_timezone_label': 'Fuseau horaire IANA',
 'schedule_editor_modal_title': 'Modifier l’heure et le fuseau horaire',
 'schedule_editor_saved': '✅ Paramètres des QOTD programmés enregistrés.',
 'schedule_editor_discarded': 'Modifications annulées.',
 'schedule_editor_expired': 'Cet éditeur de programmation a expiré. Relance `/schedule_config`.',
 'schedule_invalid': '❌ Paramètre de programmation invalide : {error}',
 'setup_permission_denied': '❌ Seul le propriétaire du serveur, le propriétaire du bot ou un membre '
                            'disposant des permissions Administrateur Discord peut utiliser /setup.',
 'dashboard': 'Tableau de bord',
 'setup_language_de': 'Allemand',
 'setup_language_fr': 'Français',
 'setup_language_it': 'Italien'})

# Additional translations for help, moderation and schedule summaries.
TEXTS.update({'help_qotd': '📝 QOTD',
 'help_qotd_text': '`/qotd` — Créer une nouvelle question du jour (utilise la langue du serveur et le salon '
                   'QOTD configuré)\n'
                   '`/random_qotd` — Générer et publier immédiatement un QOTD créé par IA\n'
                   '`/edit` — Modifier un QOTD existant\n'
                   '`/delete` — Supprimer un QOTD existant\n'
                   '`/info` — Afficher les informations d’un QOTD',
 'help_stats_text': '`/stats` — Afficher les statistiques QOTD de ce serveur\n'
                    '`/leaderboard` — Afficher le classement QOTD\n'
                    '`/history` — Afficher l’historique QOTD\n'
                    '`/me` — Afficher tes statistiques QOTD personnelles\n'
                    '`/question_week` — Afficher le QOTD ayant reçu le plus de réponses cette semaine',
 'help_management_text': '`/setup` — Configurer les rôles QOTD, un salon QOTD partagé, la langue du bot et '
                         'un salon d’annonces facultatif ; réservé aux administrateurs du serveur\n'
                         '`/schedule_qotds` — Programmer des QOTD générés par IA toutes les 1, 6, 12 ou 24 '
                         'heures (administrateurs)\n'
                         '`/schedule_config` — Afficher et modifier les paramètres des QOTD programmés avec '
                         'un éditeur interactif (administrateurs)\n'
                         '`/config` — Afficher et modifier les paramètres QOTD\n'
                         '`/logs` — Afficher les journaux QOTD\n'
                         '`/audit_log` — Afficher le journal détaillé des interactions (propriétaires '
                         'uniquement)\n'
                         '`/reset` — Réinitialiser le compteur QOTD (propriétaires uniquement)\n'
                         '`/reset_logs` — Réinitialiser tous les journaux enregistrés (propriétaires '
                         'uniquement)\n'
                         '`/maintenance` — Activer ou désactiver le mode maintenance QOTD (propriétaires '
                         'uniquement)\n'
                         '`/lock` — Verrouiller ou déverrouiller la création de QOTD (propriétaires '
                         'uniquement)\n'
                         '`/diagnostics` — Vérifier l’état du bot, les permissions et la base de données '
                         '(propriétaires uniquement)\n'
                         '`/suggest` — Soumettre une idée de QOTD à la modération\n'
                         '`/suggestions` — Examiner les idées en attente (approuver ou refuser avec un '
                         'motif)\n`/qotd_category` — Afficher, créer ou supprimer les catégories QOTD du serveur',
 'help_other_text': '`/help` — Afficher ce menu d’aide',
 'log_detail_created': 'QOTD #{number} créé. ID du message Discord : {message_id}. Question : {question}',
    'log_detail_reset_global': 'Compteur QOTD commun à toutes les langues réinitialisé.',
 'log_detail_deleted': 'QOTD #{number} supprimé. ID du message Discord : {message_id}. Question : '
                       '{question}. Message Discord supprimé : {deleted}',
 'log_detail_edited': 'Question modifiée de : {old_question} -> {question}. ID du message Discord : '
                      '{message_id}',
 'edit_confirm': '⚠️ Confirme la modification du QOTD #{number} :\n'
                 '\n'
                 '**Ancienne question :**\n'
                 '> {old_question}\n'
                 '\n'
                 '**Nouvelle question :**\n'
                 '> {question}',
 'delete_confirm': '⚠️ Confirme la suppression du QOTD #{number}. Le message Discord et son fil de discussion seront également '
                   'supprimé. Cette action est irréversible.\n'
                   '\n'
                   '> {question}',
 'log_detail_setup': 'Configuration QOTD modifiée :\n'
                     '👤 Rôle à mentionner : {mention_role}\n'
                     '🛡️ Rôle autorisé : {allowed_role}\n'
                     '📝 Salon QOTD : {qotd_channel}\n'
                     '📢 Salon d’annonces : {announcement_channel}\n'
                     '🌐 Langue du bot : {bot_language}\n'
                     '@everyone : {mention_everyone}\n'
                     '@here : {mention_here}',
 'suggestion_submitted': '✅ La suggestion **#{id}** a été envoyée aux modérateurs pour examen. En attendant, '
                         'tu peux la supprimer avec le bouton ci-dessous.',
 'suggestion_review_title': 'Suggestion en attente #{id}',
 'suggestion_approved': '✅ La suggestion **#{id}** a été publiée comme QOTD **#{number}** dans {channel}.',
 'config_editor_hint': 'Choisis un paramètre ci-dessous pour le modifier. Rien n’est enregistré avant '
                       'd’appuyer sur **Enregistrer les modifications**. Pour ne plus mentionner un rôle, '
                       'sélectionne **Rôle à mentionner** puis appuie sur **Effacer** ; @everyone et @here '
                       'peuvent rester activés sans rôle.',
 'config_select_placeholder': 'Choisis un paramètre à modifier…',
 'log_detail_config_edit': 'Configuration QOTD modifiée : {changes}',
 'suggestion_limit_reached': '❌ Tu as déjà une suggestion **#{id}** en attente d’examen :\n'
                             '> {question}\n'
                             'Tu pourras en envoyer une nouvelle après l’examen des modérateurs, ou '
                             'supprimer celle-ci avec le bouton ci-dessous.',
 'suggestion_too_short': '❌ Cette question est trop courte. Rédige une question complète (au moins '
                         '{min_length} caractères et deux mots).',
 'suggestion_junk': '❌ Cela ne ressemble pas à une vraie question. Écris quelque chose de pertinent.',
 'suggestion_review_footer': 'Suggestion {current} sur {total}',
 'suggestion_reject_modal_title': 'Refuser la suggestion #{id}',
 'suggestion_dm_approved': '✅ Ta suggestion **#{id}** sur **{server}** a été approuvée et publiée comme QOTD '
                           '**#{number}**.\n'
                           '{url}\n'
                           '\n'
                           '{question}',
 'suggestion_dm_rejected': '❌ Ta suggestion **#{id}** sur **{server}** a été refusée.\n'
                           '**Motif :** {reason}\n'
                           '\n'
                           '{question}\n'
                           '\n'
                           'Tu peux envoyer une nouvelle suggestion avec `/suggest`.',
 'schedule_status': '**QOTD programmé**\n'
                    'Statut : {status}\n'
                    'Heure de première publication : `{time}`\n'
                    'Intervalle : toutes les {interval} heures\n'
                    'Fuseau horaire : `{timezone}`\n'
                    '\n'
                    'Utilise `/schedule_qotds` avec `enabled`, `time`, `timezone` ou `interval` pour le '
                    'modifier.',
 'schedule_editor_description': 'Consulte et modifie la programmation récurrente des QOTD pour **{guild}**. '
                                'Les changements ne sont appliqués qu’après l’enregistrement.',
 'schedule_updated': 'QOTD programmé {status}.\n'
                     'Heure de première publication : `{time}` · Toutes les {interval} heures · Fuseau '
                     'horaire : `{timezone}`\n'
                     'La langue de la question suit le paramètre de langue principal de Quello sur ce '
                     'serveur.'})

# Final shared labels.
TEXTS.update({'total': '📚 Total',
 'leaderboard_creator_label': 'questions',
 'field_message': '🔗 Message'})


# Global Quello leaderboard.
TEXTS.update({'global_leaderboard_title': '🌍 Classement mondial Quello', 'global_leaderboard_description': 'Classements sur tous les serveurs utilisant Quello.', 'global_leaderboard_creators': 'Auteurs de questions', 'global_leaderboard_responders': 'Participants aux QOTD', 'global_leaderboard_streaks': 'Série actuelle', 'global_leaderboard_questions': 'questions', 'global_leaderboard_answers': 'réponses', 'global_leaderboard_days': 'jours', 'global_leaderboard_empty': 'Aucun résultat pour le moment.', 'global_leaderboard_footer': 'Statistiques globales de tous les serveurs Quello', 'global_leaderboard_failed': '❌ Impossible de charger le classement mondial. Réessaie plus tard.', 'global_leaderboard_help': '`/global_leaderboard` — Afficher les classements Quello de tous les serveurs.', 'qotd_daily_limit': 'Un QOTD a déjà été publié sur ce serveur aujourd’hui. La prochaine publication sera possible après 00:00 UTC.',
})

# Départ automatique après inactivité (réglage du serveur ; 0 = ne jamais partir).
TEXTS.update({
 'inactivity_leave_label': 'Départ automatique après inactivité',
 'inactivity_opt_never': 'Jamais (rester sur ce serveur)',
 'inactivity_opt_1': '1 mois',
 'inactivity_opt_3': '3 mois',
 'inactivity_opt_6': '6 mois',
 'inactivity_opt_12': '12 mois',
 'inactivity_period_1': '1 mois',
 'inactivity_period_3': '3 mois',
 'inactivity_period_6': '6 mois',
 'inactivity_period_12': '12 mois',
 'inactivity_leave_reason': 'Quello n\'a pas été utilisé depuis {period}.',
    'inactivity_leave_announce': '⚡ Quello quitte ce serveur en raison de son inactivité. Raison : {reason}',
    'inactivity_leave_owner_dm': 'Bonjour ! Quello a quitté votre serveur **{guild}** car il était inactif. Raison : {reason}',
 'config_pick_inactivity': 'Choisis la période d\'inactivité',
})

# Refonte de la vitrine des succès (liste déroulante alphabétique + fiche).
TEXTS.update({
 'achievement_select_placeholder': 'Choisis un succès…',
 'achievement_back_to_list': '← Retour à tous les succès',
 'achievement_names_label': 'Tous les succès (A–Z)',
    'qotd_ai_prompt': 'You are the author of today\'s Question of the Day (QOTD) for a friendly Discord community.\n\nYour task: generate EXACTLY ONE original question per request — one that people will want to answer, joke about or discuss.\n\nTARGET COMPLEXITY: THOUGHT-PROVOKING, WITH MODERATE DEPTH\n\nThe question should require genuine thought, not just recall a preference or name something.\n\nA strong question should encourage at least one of these:\n- Weighing meaningful trade-offs between different choices.\n- Exploring the consequences of a decision or hypothetical scenario.\n- Examining a belief, assumption, or situation from different perspectives.\n- Making a difficult choice where neither option is obviously best.\n- Connecting an idea to its deeper implications.\n\nPrefer questions that invite reasoning, explanation, and debate rather than answers that can be given in one word.\n\nKeep the question concise and easy to understand.\nAim for one central dilemma or idea, with at most one closely related follow-up clause.\n\nDo not confuse complexity with length. A short question with an interesting dilemma is better than a long, complicated scenario.\n\nWHAT MAKES A GOOD QUESTION\n- One main idea; a person can answer briefly, but will want to explain more.\n- Natural wording — the way a friend would ask it in chat, not a filled-in template.\n- Several interesting answers and no single "correct" one; room for jokes and disagreement.\n- Understandable at first read, without specialist knowledge, suitable for a public chat.\n\nAVOID\n- Multi-part questions and long hypothetical chains of conditions.\n- Psychological probing, moralizing, or overly personal topics.\n- Banal templates and random absurdity with no interesting idea behind it.\n- Overused openers; use them rarely and only with a genuinely new idea.\n\nVARIETY\nRotate between everyday observations, dilemmas, playful comparisons, hypothetical scenarios, opinions about games, the internet and modern culture, and creative challenges. Do not reuse the same sentence structure twice in a row.\n\nRecent questions from this server (do not repeat their wording, ideas, concepts, plots, or mechanics):\n{recent}\n\nCATEGORY NOTE\nIf a QUESTION CATEGORY is specified below, keep the question inside that category\'s topic.\n\nINTERNAL QUALITY CHECK\nBefore answering, silently verify that the question has one central idea, is easy to understand, fits the category if given, and would encourage people in a busy Discord chat to explain their views and discuss. Replace anything banal, overloaded or confusing.\n\nOUTPUT FORMAT\nReturn EXACTLY ONE finished question. No introductions, headings, numbering, explanations, comments, multiple options or self-evaluation. Do not put the question in quotation marks.\n\nÉcris la question en français.',
})
