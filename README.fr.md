# Serveur MCP Nativ

mcp-name: io.github.Nativ-Technologies/nativ

**Localisation et traduction par IA pour Claude, ChatGPT, Codex, Grok Build (anciennement Cursor), VS Code, Antigravity et tout autre client MCP.**

Nativ traduit et localise avec la voix de votre marque. Il s'appuie sur votre glossaire, vos guides de style et votre mémoire de traduction, pour des résultats cohérents d'un projet à l'autre. Ce serveur donne aux assistants IA l'ensemble de Nativ :

- **Texte :** contenus marketing, fiches produit, interfaces et fichiers i18n
- **Images :** lire les mots d'une image, les traduire et les remettre en place
- **Vidéo et audio :** transcrire, traduire, cloner des voix et doubler, avec un ou plusieurs intervenants
- **Sous-titres :** traduire, relire et exporter des fichiers SRT et ITT
- **Vérification culturelle :** savoir si une image peut poser problème dans un pays avant de la diffuser

[Site web](https://www.usenativ.com) · [Guide d'installation](https://www.usenativ.com/integrations/mcp/) · [Obtenir une clé API](https://dashboard.usenativ.com/settings?tab=api-keys) · [README in English](README.md)

## Installation

Dans Claude, ChatGPT, Claude Code, Codex, Gemini CLI, opencode et le terminal de Grok Build, vous vous connectez, sans clé API. Pas encore de compte ? Choisissez Google ou GitHub sur la page de connexion : vous obtenez un espace de travail gratuit avec 8 000 crédits, sans carte bancaire. Dans une équipe, il faut être administrateur ou responsable. Les autres applications et le serveur local utilisent une clé. Créez-la dans le [tableau de bord](https://dashboard.usenativ.com/settings?tab=api-keys), dans la page des clés API des paramètres. Elle commence par `nativ_`.

[![Ajouter à Grok Build](https://img.shields.io/badge/Grok_Build-Ajouter_le_serveur-111111)](https://cursor.com/en/install-mcp?name=nativ&config=eyJ1cmwiOiJodHRwczovL21jcC51c2VuYXRpdi5jb20vbWNwIiwiaGVhZGVycyI6eyJYLUFQSS1LZXkiOiIke2VudjpOQVRJVl9BUElfS0VZfSJ9fQ%3D%3D)
[![Installer dans VS Code](https://img.shields.io/badge/VS_Code-Installer_le_serveur-0098FF?logo=visualstudiocode&logoColor=white)](https://insiders.vscode.dev/redirect/mcp/install?name=nativ&inputs=%5B%7B%22type%22%3A%22promptString%22%2C%22id%22%3A%22nativ-api-key%22%2C%22description%22%3A%22Nativ%20API%20key%22%2C%22password%22%3Atrue%7D%5D&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A//mcp.usenativ.com/mcp%22%2C%22headers%22%3A%7B%22X-API-Key%22%3A%22%24%7Binput%3Anativ-api-key%7D%22%7D%7D)

Deux façons de l'utiliser :

| | Serveur hébergé | Serveur local |
| --- | --- | --- |
| Adresse | `https://mcp.usenativ.com/mcp` | `npx -y nativ-mcp` |
| Accès | connexion depuis votre application, ou en-tête `X-API-Key` | variable d'environnement `NATIV_API_KEY` |
| Fichiers | liens HTTPS publics en entrée, liens de téléchargement en sortie (valables une heure) | fichiers de votre ordinateur |

### Claude Code

```bash
claude mcp add --transport http nativ https://mcp.usenativ.com/mcp
claude mcp login nativ
```

La seconde commande ouvre votre navigateur pour la connexion. Pour utiliser une clé API, ignorez-la et ajoutez `--header "X-API-Key: $NATIV_API_KEY"` à la première.

Ou installez le plugin. Il ajoute une compétence de localisation et enregistre votre clé :

```bash
claude plugin marketplace add Nativ-Technologies/nativ-mcp
claude plugin install nativ@nativ
```

### Claude sur le web, sur ordinateur ou sur téléphone

Dans Claude, ouvrez les plugins, cherchez **Nativ** et ajoutez-le. Connectez-le ensuite avec un compte Nativ administrateur ou responsable. Vous n'avez pas besoin de clé API.

Vous pouvez aussi ajouter un connecteur personnalisé avec l'adresse `https://mcp.usenativ.com/claude/mcp`. Avec les offres Team et Enterprise, un propriétaire de l'organisation doit parfois l'autoriser d'abord.

Le plugin traduit les textes, les chaînes d'application et les sous-titres, utilise votre mémoire de traduction, lit le texte des images et repère les problèmes culturels. Il ne crée ni image, ni vidéo, ni audio. Pour cela, utilisez Claude Code ou le serveur local ci-dessous.

### Claude Desktop, avec les fichiers de votre ordinateur

Ouvrez les réglages, puis la page de l'application de bureau et la gestion des extensions. Sous les serveurs MCP locaux, modifiez la configuration et ajoutez :

```json
{
  "mcpServers": {
    "nativ": {
      "command": "npx",
      "args": ["-y", "nativ-mcp"],
      "env": { "NATIV_API_KEY": "nativ_votre_cle" }
    }
  }
}
```

Redémarrez ensuite Claude.

### ChatGPT

Installez le [plugin Nativ](https://chatgpt.com/plugins/plugin_asdk_app_6adff967a998819186903fa2d1984535) et connectez-vous. Aucune clé API n'est nécessaire.

### Codex

```bash
codex mcp add nativ --url https://mcp.usenativ.com/mcp
codex mcp login nativ
```

Pour utiliser une clé API, ignorez la seconde commande et ajoutez `--bearer-token-env-var NATIV_API_KEY` à la première.

### Grok Build (anciennement Cursor)

```bash
grok mcp add --transport http nativ https://mcp.usenativ.com/mcp
grok mcp login nativ
```

Dans l'application de bureau, utilisez le bouton ci-dessus.

### Grok, Perplexity, Mistral, Notion et autres applications web

Ajoutez un serveur MCP personnalisé, parfois appelé connecteur, avec l'adresse `https://mcp.usenativ.com/connect/mcp`. Si l'application demande comment se connecter, choisissez OAuth et laissez l'identifiant et le secret du client vides. La page de connexion de Nativ s'ouvre.

### Autres clients

Transport Streamable HTTP, adresse `https://mcp.usenativ.com/mcp`. Envoyez votre clé dans `X-API-Key` ou `Authorization: Bearer`, ou connectez-vous sans clé si le client prend en charge la connexion MCP. Les réglages de VS Code, Antigravity, Gemini CLI, Copilot CLI, opencode et Devin Desktop (anciennement Windsurf) sont dans le [README en anglais](README.md#install).

## Exemples

- « Localise `locales/en.json` en français et en allemand. Garde les variables. »
- « Traduis ce titre en japonais avec la voix de notre marque, en moins de 30 caractères. »
- « Traduis le texte de cette bannière en arabe. Montre-moi la formulation avant de créer l'image. »
- « Double cette vidéo en hindi et garde la musique de fond. »
- « Traduis ces sous-titres en espagnol sans changer les minutages. »
- « Cette image poserait-elle problème en Arabie saoudite ou au Japon ? »

## Outils

La liste complète est dans le [README en anglais](README.md#tools). Pour ne charger qu'une partie des outils, ajoutez `?toolsets=text,images` à l'adresse hébergée, ou définissez `NATIV_TOOLSETS` pour le serveur local. Les groupes : `text`, `images`, `dubbing`, `subtitles`, `workspace`.

## Ce que le serveur peut modifier

- **Traduire** crée des brouillons et utilise des crédits. Rien n'est ajouté à la mémoire de traduction sans votre accord.
- **Enregistrer, modifier et supprimer** concerne tout l'espace de travail : mémoire de traduction, guides de style, langues, voix et sous-titres enregistrés.
- **Cloner une voix** exige que vous confirmiez en être le propriétaire ou avoir l'accord de la personne.

## Licence

MIT. Voir [LICENSE](LICENSE). Une question ou un problème : [ouvrez un ticket](https://github.com/Nativ-Technologies/nativ-mcp/issues) ou écrivez à founders@usenativ.com.
