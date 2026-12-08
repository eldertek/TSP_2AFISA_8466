# Carnet de labo - Amandine LINCK

[01/10/26]
Clône du dépôt IA_declic de l'équipe, puis création de l'environnement virtuel et installation des dépendances. 

J'ai ensuite créé le projet Django, lancé le serveur pour la première fois. J'ai ensuite créé l'application de recherche avec une vue accueil et un template en Tailwind et ses URLs.

On a aussi confirmé aujourd'hui que Marin a bien quitté le groupe (sachant qu'il est absent depuis plusieurs séances). On a donc discuté avec Théo pour savoir ce qu'on allait pouvoir faire et comment est-ce qu'on va se répartir le travail. 

Au final, on pense pouvoir rendre l'application dans les temps, étant donné que du temps était déjà prévu en plus pour des tests et éventuellement des fonctionnalités supplémentaires. On se concentre pour l'instant sur les fonctions nécessaires à l'application. Pour les fonctionnalités supplémentaires on verra si on a le temps plus tard. 

Niveau répartition globalement Théo reprend le travail de Marin et je continue sur mes tâches. On a décidé de se répartir les tâches comme ça car il a déjà de l'expérience et est à l'aise avec le développement tandis que moi je débute. 


[08/10/26]
Comme Marin est parti mais gardait les droits sur le dépôt initial, on a basculé sur un nouveau dépôt GitHub sur le compte de Théo. Je me suis occupée de réécrire le cahier des charges pour refléter le passage à deux, la nouvelle répartition et le planning ajusté, puis je l'ai préparé pour le dépôt Moodle. 

J'ai aussi installé black et isort dans VSCode (comme demandé par Théo) et commencé une fausse fonction de recherche afin de pouvoir avancer sur l'interface sans attendre le vrai moteur de reconnaissance faciale. 

[15/10/26]
Après une lecture détaillée des consignes officielles du module : Docker obligatoire avec PostgreSQL et un reverse proxy, suivi dans les issues Git. J'ai mis à jour le cahier des charges en version 2.1 pour découper clairement les fonctionnalités en lots (MVP puis lots de 1 à 3), ajouter PostgreSQL et DockerCompose dans la stack technique et compléter l'historique des versions, puis j'ai déposé le document sur Moodle pour l'échéance du 18 octobre. 

[04/11/26]
J'étais absente à cette séance car malade, je n'ai donc pas avancé sur le projet.

[05/11/26]
J'ai terminé la base de l'interface de recherche (T5): la fausse fonction rechercher(photo) dans recherche/service.py qui renvoie une liste de dictionnaires (photo, événement, date, score), le formulaire d'envoi dans accueil.html, la vue POST qui récupère le fichier et l'affichage des résultats en grille de cartes Tailwind.

Comme c'était ma première prise en main de Django et Tailwind, j'ai passé un peu de temps à déboguer des erreurs classiques (un {% for %} non fermé, un nom de variable qui ne correspondait pas à la clé du dictionnaire, des classes de grille placées sur le mauvais conteneur, etc.), mais toute la page de recherche s'affiche maintenant correctement. 

[07/11/26 - 11/11/26]
J'ai attaqué la partie connexion (T8) après avoir recalé nos échéances sur la version 2.1 du cahier des charges. J'ai inclus les URLs d'authentification de Django sous accounts/ dans config/urls.py et créé le template registration/login.html en voyant l'erreur TemplateDoesNotExist : Django fournit la vue de connexion mais pas la page HTML et ça je ne le savais pas.

J'ai protégé l'accueil avec login_required et testé la connexion avec un compte créé via createsuperuser. On peut créer un compte avec à peu près n'importe quelle adresse donc il faut encore que je fasse la restriction aux adresses de l'école. 

[12/11/26]
J'ai terminé la restriction d'inscription aux adresses de l'école (télécom sudparis et imtbs) (T8) en créant SchoolEmailUserCreationForm qui hérite de UserCreationForm. La méthode clean_username refuse toute adresse qui ne finit pas par @telecom-sudparis.eu ou @imt-bs.eu. J'ai ensuite ajouté la vue register, la page registration/register.html et un lien depuis la page de connexion. 

J'ai eu des petits blocages en codant la validation (encore liés à ma découverte de Django), par exemple : au début je voulais lire directement cleaned_data au lieu d'appeler super().clean_username() pour garder les vérifications de Django. 
J'ai testé les cas directement dans python manage.py shell avec is_valid() et errors.

[13/11/26]
J'ai finalisé la connexion et la déconnexion en configurant LOGIN_REDIRECT_URL et LOGOUT_REDIRECT_URL, et en passant le bouton de déconnexion en formulaire POST avec csrf_token puisque GET n'est plus accepté dans les versions récentes de Django. J'ai aussi écrit deux tests unitaires pour vérifier qu'une adresse académique est acceptée et qu'une adresse Gmail est refusée. 

J'avais écrit mes noms de fonctions et de fichiers en français au début, Théo me l'a fait remarqué et a changé les noms des fichiers, j'ai donc corrigé les imports dans les tests, la balise url du bouton de déconnexion et réglé un conflit de merge sur config/settings.py en gardant à la fois sa config PostgreSQL et mes redirections. J'ai enfin installé DockerDesktop pour tester en local. Le conteneur web plantait au démarrage parce que Git sous Windows convertissait entrypoint.sh en fins de ligne CRLF illisibles par Linux. J'ai ajouté un .gitattributes pour forcer les fins de ligne LF sur les scripts .sh. 

[14/11/26]
J'ai lancé l'internationalisation (i18n) pour que le site existe en français et en anglais. Après avoir installé gettext, j'ai configuré LANGUAGES, LOCALE_PATHS (en corrigeant une erreur ImproperlyConfigured parce qu'il faut une liste [BASE_DIR / "locale"]) et LocaleMiddleware entre SessionMiddleware et CommonMiddleware dans settings.py.

J'ai passé les textes de login.html, resgiter.html et home.html en anglais avec {% translate %}, puis {% blocktranslate %} pour les phrases contenant une variable, et rendu l'attribut lang dynamique avec get_current_language. J'ai aussi mis à jour les issues #3, #6 et #12 et fermé la #6 maintenant que T8 est terminée. 

[21/11/26]
J'ai passé les messages de search/forms.py en gettext_lazy et formaté black et isort pour garder la CI au vert. J'ai ensuite ajouté le bouton de retrait des données faciales dans home.html (formulaire POST vers remove_from_index avec fenêtre de confirmation) et terminé la galerie F5 : affichage des photos avec lien vers l'image d'origine, libellé No album. quand il n'y a pas d'album, et message No results found. affiché uniquement après un POST pour éviter qu'il apparaisse au chargement de la page. 

En testant la recherche sur mes propres photos, rien ne ressortait, aucun visage n'était détecté. J'ai fini par voir qu'une photo de2687px renvoyait 0 visage alors que la même réduite à 1680px en renvoyait 1. J'ai remonté le bug à Théo sur l'issue #12. 

[22/11/26]
J'ai mis à jour mes commentaires sur les issues #3, #8 et #12 puis branché le téléchargement en archive ZIP (F10, issue #11) dans home.html : un formulaire POST vers download_archive autour de la grille, une case à cocher photo_ids sur chaque carte et un bouton Download selection. 
Testé sous Docker : l'archive photos.zip se télécharge bien avec uniquement les photos cochées. 

[25/11/26]-[26/11/26]
Je me suis attaquée au design global en créant un template parents templates/base.html (chargement de Tailwind et des statiques, barre de navigation sombre, lien d'indexation réservé au staff et déconnexion) pour ne plus dupliquer le code sur chaque page. J'ai configuré STATICFILES_DIRS dans config/settings.py et créé static/css/style.css avec les polices de Déclic Yaro et Fabrikat. 

J'ai appliqué cet héritage sur les pages de connexion, d'inscription (en veillant à garder les champs username, password1 et password2 attendus par UserCreationForm et l'affichage des erreurs), d'accueil et sur les pages d'erreur 403.html et 404.html (avec un objectif photo pour remplacer le zéro). J'ai ensuite bouclé l'i18n : derniers textes de indexing/index.html passés en balises de traduction, route i18n/ ajoutée dans config/urls.py, sélecteur FR/EN dans le header, génération du catalogue avec makemessages -l fr -i .venv, rédaction des traductions locale/fr/LC_MESSAGES/django.po et compilation en django.mo. Le passage français/anglais fonctionne sur l'ensemble du site.

[27/11/26]
J'ai revu toute la palette de couleurs dans style.css parce que la page d'accueil manquait de contraste : j'ai gardé un header sombre avec un fond pastel plus clair, des accents rose, menthe et bleu ciel, et un dégradé CSS animé dans le titre INTêtes. J'ai ensuite habillé la page d'indexation staff et la apge 500.html en la laissant volontairement autonome (sans extends ni static, tout en gardant la phrase attendue par le test CI).

Pour répondre à l'issue #17, j'ai intégré HTMX dans base.html et branché la recherche photo dans home.html. J'ai extrait la galerie dans un template partiel search/_results.html et adapté search/views.py pour ne renvoyer que ce fragment lorsque l'en-tête HX-Request est présent. J'ai aussi adapté la barre d'import pour qu'elle reste sur téléphone, passé les messages Python de indexing/views.py en gettext et recompilé les traductions avant la soutenance blanche en fin d'après-midi. 

[01/12/26]
J'ai branché les notifications en temps réel côté front (T11, issue #10) sur le backend WebSocket préparé par Théo. Comme je n'avais jamais écrit de JavaScript, j'ai pris le temps de comprendre comment ouvrir une connexion WebSocket sur /ws/notifications/ (uniquement dans {% if user.is_authenticated %} dans base.html), décoder le JSON avec JSON.parse et créer dynamiquement une notification toast en bas à droite avec textContent, qui se ferme au clic ou après six secondes. Testé sous Docker entre deux onglets : dès que le worker Celery termine l'indexation d'une nouvelle photo d'un compte connu, le toast apparaît en direct sans recharger la page.

[07/12/26]
On a décidé d'ajouter une galerie côté staff pour consulter les visages regroupés non encore associés à un compte (/indexing/faces/), un peu comme la galerie Personnes sur iPhone. J'ai écrit les trois vues dans indexing/views.py sans toucher aux modèles : la liste des Person sans utilisateur avec annotate et prefetch_related pour éviter les requêtes N+1, une vue face_crop qui découpe à la volée une miniature carrée 256x256 en JPEG avec Pillow à partir des coordonnées box_x/y/w/h, et une page détail person_detail.html affichant toutes les photos de la personne au clic.

J'ai déclaré les trois routes dans indexing/urls.py, ajouté le lien Faces dans le header staff, mis en place le style des bulles dans style.css, formaté avec black et isort et complété les traductions. Au moment du git pull, j'ai résolu un petit conflit dans django.po pour garder à la fois mes traductions et celles de la jauge de confiance ajoutée par Théo, puis recompilé django.mo. Une fois la CI passée au vert, j'ai documenté et fermé mes issues #3, #10 et #17.

