# NotebookLM / Gemini Notebook connection status

The original Personal AI Hub does **not** include a NotebookLM connector. Google's official Cloud documentation describes a preview API for **Gemini Notebook for business / NotebookLM Enterprise**. The documented operations include notebook creation and management; access requires an eligible Enterprise license, Google Cloud project, OAuth user authentication, and the documented IAM role. This is not equivalent to the consumer NotebookLM web app or a general-purpose chat API.

Official documentation: https://docs.cloud.google.com/gemini/enterprise/notebooklm-enterprise/docs/api-notebooks

This project does not automate consumer NotebookLM browser sessions or store Google session cookies for NotebookLM. Community browser/cookie-based connectors are not included because they can expose authenticated Google sessions and may break when the website changes.

For ordinary Google Workspace data, see google-workspace-mcp.json. Google's official remote MCP servers are available for Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat, Tasks, and People API. They must be separately enabled and authorized in a Google Cloud project; add them to a compatible MCP host alongside Personal AI Hub. The example is a server map, not a completed OAuth authorization.
