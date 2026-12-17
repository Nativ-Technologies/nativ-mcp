# <a name="nativ-mcp-server"></a>Serveur Nativ MCP

mcp-name: io.github.Nativ-Technologies/nativ

La localisation par IA pour tout outil compatible avec MCP : [Claude Code](https://docs.anthropic.com/en/docs/claude-code), [Cursor](https://cursor.sh), [Windsurf](https://codeium.com/windsurf) et d’autres.

[Nativ](https://usenativ.com) est une plateforme de localisation qui traduit vos contenus par IA en respectant votre voix de marque, votre mémoire de traduction, vos glossaires et vos guides de style. Ce serveur MCP intègre le moteur de localisation de Nativ à votre environnement de développement.

[![Registre MCP officiel : Nativ](https://img.shields.io/badge/Official%20MCP%20Registry-Nativ-5A45FF)](https://registry.modelcontextprotocol.io/?search=io.github.Nativ-Technologies%2Fnativ)
[![Badge MCP](https://lobehub.com/badge/mcp/nativ-ai-nativ-mcp)](https://lobehub.com/mcp/nativ-ai-nativ-mcp)

---

## <a name="why-use-nativ-via-mcp"></a>Pourquoi utiliser Nativ avec MCP ?

- **Traduisez dans votre contexte** — Localisez chaînes, textes et contenus depuis votre éditeur, sans ouvrir de navigateur.
- **Respectez votre mémoire de traduction** — Nativ la consulte avant chaque traduction pour garantir la cohérence de votre projet.
- **Appliquez votre voix de marque** — Nativ respecte automatiquement le ton, la formalité et les guides de style de votre équipe.
- **Révisez et approuvez** — Ajoutez les traductions approuvées à votre mémoire depuis l’éditeur pour améliorer les prochaines traductions.
- **Utilisez plusieurs formats** — Nativ prend en charge JSON, CSV, Markdown et le texte libre.

## <a name="quick-start"></a>Prise en main

Pour une connexion distante via Streamable HTTP, consultez [MCP hébergé](docs/hosting.md).
Les appels hébergés transmettent votre clé API dans l’en-tête `X-API-Key`. La configuration stdio ci-dessous lit `NATIV_API_KEY` dans l’environnement.
Les clients API qui n’acceptent que JSON peuvent importer [le schéma des outils](https://mcp.usenativ.com/json-openapi.json) et appeler `/tools/{tool_name}` avec des URL de médias HTTPS.

### <a name="1-get-a-nativ-api-key"></a>1. Créez une clé API Nativ

Inscrivez-vous sur [dashboard.usenativ.com](https://dashboard.usenativ.com), ouvrez **Settings → API Keys**, puis créez une clé. Elle ressemble à `nativ_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`.

### <a name="2-install"></a>2. Installez le serveur

Ajoutez cette configuration à votre client MCP. Les exemples `npx` ci-dessous nécessitent macOS ou Linux.

#### <a name="claude-code-claude-desktop"></a>Claude Code / Claude Desktop

Pour Claude Desktop, modifiez `~/Library/Application Support/Claude/claude_desktop_config.json` sur macOS ou `%APPDATA%\Claude\claude_desktop_config.json` sous Windows. Pour Claude Code, ajoutez la même entrée `mcpServers` dans `~/.claude.json` ou dans un fichier `.mcp.json` du projet.

```json
{
  "mcpServers": {
    "nativ": {
      "command": "npx",
      "args": ["-y", "nativ-mcp"],
      "env": {
        "NATIV_API_KEY": "nativ_your_api_key_here"
      }
    }
  }
}
```

#### <a name="cursor-cursormcpjson-in-your-project-or-cursormcpjson-globally"></a>Cursor (`.cursor/mcp.json` dans votre projet ou `~/.cursor/mcp.json` au niveau global)

```json
{
  "mcpServers": {
    "nativ": {
      "command": "npx",
      "args": ["-y", "nativ-mcp"],
      "env": {
        "NATIV_API_KEY": "nativ_your_api_key_here"
      }
    }
  }
}
```

#### <a name="windsurf"></a>Windsurf

```json
{
  "mcpServers": {
    "nativ": {
      "command": "npx",
      "args": ["-y", "nativ-mcp"],
      "env": {
        "NATIV_API_KEY": "nativ_your_api_key_here"
      }
    }
  }
}
```

> **Remarque :** `npx` télécharge automatiquement le paquet au premier lancement ; vous n’avez pas besoin de l’installer manuellement. Sur macOS et Linux, si `uv` n’est pas déjà installé, le wrapper l’installe automatiquement au premier lancement. Le wrapper appelle les commandes Unix `which` et `sh` ; il ne fonctionne donc pas sous Windows natif. Sous Windows, installez `uv` et utilisez la configuration `uvx` ci-dessous.
>
> <details><summary>Autre méthode : utilisez directement <code>uvx</code></summary>
>
> Si `uv` est déjà installé et que vous préférez éviter le wrapper npm :
>
> ```json
> {
>   "mcpServers": {
>     "nativ": {
>       "command": "uvx",
>       "args": ["nativ-mcp"],
>       "env": {
>         "NATIV_API_KEY": "nativ_your_api_key_here"
>       }
>     }
>   }
> }
> ```
>
> **Conseil macOS :** Si Cursor ou Claude Desktop affiche `spawn uvx ENOENT`, l’application graphique ne récupère pas le PATH de votre shell. Indiquez le chemin complet (par exemple, `"command": "/Users/you/.local/bin/uvx"`) ou lancez-la dans un shell de connexion : `"command": "/bin/sh", "args": ["-lc", "uvx nativ-mcp"]`.
>
> </details>

### <a name="3-use-it"></a>3. Utilisez le serveur

Demandez à votre assistant :

- *« Traduisez "Welcome back!" en français et en allemand. »*
- *« Recherchez les traductions existantes de "Sign up" dans notre mémoire de traduction. »*
- *« Quels guides de style utilisons-nous pour la localisation ? »*
- *« Localisez ces chaînes i18n dans toutes les langues configurées. »*
- *« Vérifiez cette traduction allemande à l’aide de notre mémoire de traduction et de notre voix de marque. »*

## <a name="workflow-reference"></a>Référence des flux de travail

Le serveur propose **54 outils**. Consultez la
[référence complète des fonctionnalités](docs/capabilities.md) pour connaître leurs noms et le
[guide d’utilisation et des résultats](docs/using-nativ.md) pour le contexte, les fichiers, la révision et l’exportation.
Le tableau ci-dessous présente une sélection, pas le catalogue complet.

- **Texte** : Consultez les consignes du projet, recherchez dans la mémoire, traduisez le contenu, puis enregistrez séparément les paires approuvées.
- **Images** : Extrayez le texte, vérifiez les remplacements, puis générez une image candidate. Le résultat reste une image matricielle.
- **Audio/vidéo** : Consultez les capacités et les voix, transcrivez les passages, traduisez les répliques liées, révisez-les, puis générez l’audio. Le doublage ne traduit pas l’image.
- **Sous-titres enregistrés** : Consultez les lignes à réviser, enregistrez vos modifications, puis régénérez l’export. Le classeur de contrôle qualité est un livrable distinct.
- **Intégrations personnalisées** : Utilisez le serveur MCP local ou hébergé, ou l’adaptateur JSON. L’API REST et les SDK suivent leurs propres contrats de requête.

### <a name="chatgpt-is-a-separate-connection"></a>ChatGPT utilise une connexion distincte

Le point de terminaison complet `https://mcp.usenativ.com/mcp` utilise une clé API Nativ et expose les 54 outils.
Le point de terminaison spécialisé `https://mcp.usenativ.com/chatgpt/mcp` utilise OAuth et propose sept outils de rédaction, d’image, de contexte et de mémoire.
Il n’accepte pas de clé API Nativ fournie manuellement et n’expose pas les outils complets d’audio, de sous-titres et d’administration.
Un point de terminaison fonctionnel ne prouve pas qu’un annuaire public approuve le plugin. Le GPT personnalisé existant est un service distinct.
Consultez les [limites d’authentification](docs/hosting.md#authentication-boundaries).

## <a name="tools"></a>Outils

| Outil | Description |
|------|-------------|
| `translate` | Traduire du texte avec tout le moteur de localisation (mémoire, guides de style, voix de marque et glossaire) |
| `translate_batch` | Traduire plusieurs textes vers une même langue en un seul appel |
| `search_translation_memory` | Rechercher des traductions existantes dans la mémoire |
| `add_translation_memory_entry` | Ajouter une traduction approuvée à la mémoire pour la réutiliser |
| `get_languages` | Lister les langues configurées et leurs paramètres de formalité et de style |
| `get_translation_memory_stats` | Consulter les statistiques de la mémoire : nombre total d’entrées, sources et répartition |
| `get_style_guides` | Lister les guides de style, leur contenu et leur état |
| `get_brand_voice` | Lire les consignes de voix de marque appliquées aux traductions |
| `extract_image_text` | Extraire le texte d’une image dans l’ordre de lecture |
| `localize_image` | Remplacer le texte d’une image par sa traduction sans modifier la mise en page ni les éléments graphiques |
| `check_image_cultural_fit` | Repérer les risques culturels d’une image selon les marchés cibles |
| `transcribe_audio` | Transcrire un fichier audio ou vidéo local (brouillon gratuit ; la synthèse est facturée) |
| `parse_audio_script` | Analyser un script (.txt/.docx/.pdf/.srt/.itt) au lieu de transcrire un enregistrement |
| `list_voices` | Lister les voix disponibles pour le doublage |
| `preview_voice` | Enregistrer un court aperçu vocal au format WAV |
| `get_voice_consent_script` | Obtenir le texte de consentement requis pour le clonage vocal |
| `synthesize_audio` | Générer et enregistrer une voix off localisée facturée, avec option de vidéo MP4 doublée |
| `register_video` | Enregistrer une vidéo source pour un assemblage ultérieur |
| `remux_video` | Assembler un fichier WAV avec une vidéo enregistrée |
| `parse_subtitle` | Analyser un SRT/ITT local pour en extraire les sous-titres horodatés |
| `localize_subtitles` | Traduire des sous-titres en mémoire à partir d’un SRT/ITT et/ou de la transcription vidéo |
| `clone_voice` | Créer un clone vocal Google à partir d’un échantillon de voix et d’un consentement oral |
| `create_byo_voice` | Créer et enregistrer un clone de la voix du locuteur d’origine à partir d’un fichier audio/vidéo, ou un clone Google avec consentement |
| `delete_saved_voice` | Supprimer un clone vocal enregistré sur demande |
| `get_audio_capabilities` | Consulter les limites de durée des médias et les critères d’admissibilité des contenus longs |
| `transcribe_audio_detailed` | Obtenir la transcription complète avec segments, identifiants des locuteurs, horodatages et identifiants des médias |
| `translate_dialogue` | Traduire ensemble les répliques liées, avec horodatages et données de révision |
| `synthesize_audio_advanced` | Créer un doublage avec des voix par locuteur, de la musique, un minutage précis et les données de révision |
| `localize_video_dialogue` | Doubler une vidéo à plusieurs locuteurs en suivant le flux de Playground |
| `review_video_dialogue` | Vérifier un doublage sans le régénérer |
| `rerun_video_dialogue` | Régénérer des répliques sélectionnées et conserver le reste du brouillon |
| `upload_subtitle` | Enregistrer un SRT/ITT source, avec localisation automatique facultative |
| `list_subtitles` | Lister les sources de sous-titres et les fichiers localisés |
| `localize_subtitle_file` | Traduire un fichier ITT déjà enregistré |
| `get_subtitle_download_url` | Obtenir une URL temporaire pour télécharger un sous-titre enregistré |
| `delete_subtitle` | Supprimer un sous-titre enregistré sur demande |
| `get_subtitle_review` | Lire les résultats du contrôle qualité et l’état d’approbation des sous-titres |
| `update_subtitle_review` | Enregistrer les traductions révisées et leur approbation |
| `export_subtitle` | Exporter des sous-titres avec les modifications de révision, ou un classeur de contrôle qualité |
| `list_translation_memory_entries` | Lister et paginer les entrées de mémoire avec leurs identifiants |
| `update_translation_memory_entry` | Modifier une entrée existante ou activer/désactiver son utilisation |
| `delete_translation_memory_entry` | Supprimer une entrée de mémoire sur demande |
| `list_language_settings` | Lire les paramètres linguistiques complets et leurs identifiants |
| `get_language_formality_options` | Lister les niveaux de formalité disponibles |
| `update_language_formality` | Enregistrer le niveau de formalité d’une langue de l’espace de travail |
| `update_language_custom_style` | Enregistrer ou effacer les consignes de style propres à une langue |
| `list_style_guides` | Lire le contenu complet des guides de style et leurs identifiants |
| `get_combined_prompt` | Lire les consignes de marque et les guides de style activés |
| `create_style_guide` | Créer un guide de style pour l’espace de travail |
| `update_style_guide` | Modifier un guide de style existant ou activer/désactiver son usage |
| `delete_style_guide` | Supprimer un guide de style sur demande |
| `upload_style_guide` | Importer un guide de style depuis un fichier .txt ou .docx |
| `reorder_style_guides` | Enregistrer l’ordre des guides de style |
| `submit_translation_feedback` | Enregistrer un commentaire ou une note d’approbation |

Les 54 outils sont disponibles en local et via le serveur MCP hébergé. Les outils existants conservent leurs paramètres et leurs résultats. Le clonage vocal utilise l’API existante et exige que l’utilisateur confirme qu’il possède la voix ou qu’il a l’autorisation de la cloner. Consultez
[l’audit de couverture des flux de travail](https://github.com/Nativ-Technologies/nativ-mcp/blob/main/docs/capabilities.md)
pour voir les exemples de doublage avec une voix originale et de sous-titres enregistrés.

## <a name="resources"></a>Ressources

| URI | Description |
|-----|-------------|
| `nativ://languages` | Langues configurées (JSON) |
| `nativ://style-guides` | Guides de style (JSON) |
| `nativ://brand-prompt` | Consignes de voix de marque (JSON) |
| `nativ://tm/stats` | Statistiques de la mémoire de traduction (JSON) |

## <a name="prompts"></a>Prompts

| Prompt | Description |
|--------|-------------|
| `localize-content` | Parcours guidé pour localiser du contenu dans les langues cibles |
| `review-translation` | Vérifier une traduction à l’aide de la mémoire, des guides de style et de la voix de marque |
| `batch-localize-strings` | Localiser des chaînes i18n par lot et structurer le résultat |

## <a name="examples"></a>Exemples

### <a name="translate-a-marketing-headline"></a>Traduire un titre marketing

```
Vous : Traduisez "The future of luxury, delivered" en français et en japonais

IA : [appelle translate pour chaque langue]

Traduction (français) : "L'avenir du luxe, livré chez vous"
  Correspondance TM : 0 % — nouvelle traduction, aucune entrée TM antérieure
  Justification : "Livré chez vous" ajoute une touche personnelle absente du
  sens littéral de "livré", en accord avec la voix premium mais accessible de la marque.

Traduction (japonais) : "ラグジュアリーの未来を、あなたの元へ"
  Correspondance TM : 45 % partielle — motif similaire trouvé dans la TM (source brand_voice)
```

### <a name="check-existing-translations"></a>Vérifier les traductions existantes

```
Vous : Avons-nous des traductions de "Add to cart" dans notre TM ?

IA : [appelle search_translation_memory]

Résultats TM pour "Add to cart" (3 correspondances) :
- 95% [fort] "Add to cart" → "Ajouter au panier" (source : approved)
- 95% [fort] "Add to cart" → "In den Warenkorb" (source : brand_voice)
- 72% [partiel] "Add items to cart" → "Ajouter des articles" (source : phrase_tm)
```

### <a name="batch-localize-i18n-strings"></a>Localiser des chaînes i18n par lot

```
Vous : Localisez ces chaînes en français :
  - "Sign up"
  - "Log in"
  - "Forgot password?"
  - "Continue with Google"

IA : [appelle translate_batch]

Traduction par lot en français (4 éléments) :
1. "Sign up" → "S'inscrire" (TM 100%)
2. "Log in" → "Se connecter" (TM 100%)
3. "Forgot password?" → "Mot de passe oublié ?" (TM 92%)
4. "Continue with Google" → "Continuer avec Google" (TM 85%)
```

## <a name="configuration"></a>Configuration

| Variable d’environnement | Obligatoire | Description |
|---------------------|----------|-------------|
| `NATIV_API_KEY` | Oui | Votre clé API Nativ (`nativ_xxx...`) |
| `NATIV_API_URL` | Non | URL de base de l’API (par défaut : `https://api.usenativ.com`) |

## <a name="how-it-works"></a>Fonctionnement

Ce serveur MCP relie votre assistant de codage à l’API Nativ :

```
┌─────────────────────┐     ┌──────────────┐     ┌─────────────────┐
│  Claude / Cursor /  │────▶│  Nativ MCP   │────▶│   API Nativ     │
│  Windsurf / etc.    │◀────│  Serveur     │◀────│ (Traduction,    │
│                     │     │  (stdio)     │     │  TM, Styles)    │
└─────────────────────┘     └──────────────┘     └─────────────────┘
```

Le serveur MCP s’exécute en local via stdio. Il s’authentifie avec votre clé API, puis appelle l’API Nativ en votre nom. Votre assistant accède aux outils, ressources et prompts de Nativ comme à des fonctions natives.

## <a name="development"></a>Développement

```bash
# Cloner le dépôt
git clone https://github.com/Nativ-Technologies/nativ-mcp.git
cd nativ-mcp

# Configurer l’environnement
uv venv
source .venv/bin/activate
uv pip install -e .

# Lancer le serveur (pour test)
NATIV_API_KEY=nativ_xxx nativ-mcp

# Lancer MCP Inspector
NATIV_API_KEY=nativ_xxx npx @modelcontextprotocol/inspector uv run nativ-mcp
```

## <a name="license"></a>Licence

MIT — voir [LICENSE](LICENSE).

## <a name="links"></a>Liens

- [Plateforme Nativ](https://usenativ.com)
- [Tableau de bord Nativ](https://dashboard.usenativ.com)
- [Protocole MCP](https://modelcontextprotocol.io)
- [Signaler des problèmes](https://github.com/Nativ-Technologies/nativ-mcp/issues)
