"""Narrative definitions: CoinGecko category ids -> display name, plus keyword
fallbacks used to bucket brand-new Solana pools that CoinGecko has not categorised yet."""

NARRATIVES = [
    # id (CoinGecko category), display name, keywords for fallback classification of fresh pools
    ("solana-meme-coins",   "Solana Memecoins",      ["inu", "doge", "pepe", "cat", "meme", "wif", "bonk", "frog", "baby", "elon"]),
    ("ai-meme-coins",       "AI Memes",              ["gpt", "grok", "ai", "bot", "robot", "neural"]),
    ("ai-agents",           "AI Agents",             ["agent", "agi", "eliza", "swarm", "autonomous"]),
    ("defai",               "DeFAI",                 ["defai", "yield agent", "trading agent"]),
    ("x402-ecosystem",      "x402 / Agent Payments", ["x402", "payai", "pay"]),
    ("real-world-assets-rwa","RWA",                  ["rwa", "treasury", "bond", "gold", "real world", "yield"]),
    ("tokenized-stock",     "Tokenized Stocks",      ["xstock", "stock", "tsla", "nvda", "aapl", "coin stock", "spy"]),
    ("xstocks-ecosystem",   "xStocks",               ["xstock", "backed"]),
    ("tokenized-commodities","Tokenized Commodities",["gold", "silver", "xaut", "paxg", "oil"]),
    ("depin",               "DePIN",                 ["depin", "node", "sensor", "wifi", "gpu", "compute", "render", "hivemapper"]),
    ("pump-fun",            "Pump.fun Ecosystem",    ["pump"]),
    ("letsbonk-fun-ecosystem","LetsBonk Ecosystem",  ["bonk"]),
    ("launchpad",           "Launchpads",            ["launch", "pad"]),
    ("socialfi",            "SocialFi",              ["social", "fan", "creator", "tip"]),
    ("decentralized-perpetuals","Perp DEXs",         ["perp", "drift", "jupiter perp", "leverage"]),
    ("privacy",             "Privacy",               ["privacy", "zk", "private", "shield"]),
    ("dog-themed-coins",    "Dog Coins",             ["dog", "doge", "inu", "puppy", "shib"]),
    ("cat-themed-coins",    "Cat Coins",             ["cat", "kitty", "meow", "popcat"]),
    ("tiktok-meme",         "TikTok Memes",          ["tiktok"]),
    ("trump-affiliated-tokens","Political / Trump",  ["trump", "melania", "maga", "biden"]),
    ("gaming",              "Gaming",                ["game", "play", "gamefi", "quest"]),
    ("payment-solutions",   "Payments",              ["pay", "usdc", "remit"]),
    ("liquid-staking",      "Liquid Staking",        ["jito", "msol", "stake", "lst"]),
    ("decentralized-science-desci","DeSci",          ["desci", "science", "bio"]),
]
