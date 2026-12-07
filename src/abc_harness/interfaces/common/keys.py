"""Where the researcher gets each key, for every front end that asks for one."""

# Where to get each key, shown before asking for it.
WHERE = {
    "ANTHROPIC_API_KEY": "console.anthropic.com, API Keys",
    "DEEPSEEK_API_KEY": "platform.deepseek.com, API Keys",
    "MOONSHOT_API_KEY": "platform.moonshot.cn (the China platform; an international key does not work)",
    "OPENAI_API_KEY": "platform.openai.com, API keys",
    "DASHSCOPE_API_KEY": "Alibaba Model Studio, Beijing region (a Singapore-region key does not work)",
    "MODAL_TOKEN_ID": "modal.com, Settings, API Tokens (the token id, ak-...)",
    "MODAL_TOKEN_SECRET": "modal.com, Settings, API Tokens (the token secret, as-...)",
}
