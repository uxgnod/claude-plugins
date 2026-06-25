# claude-plugins

Dx's Claude Code plugin marketplace. Add it once, then install any plugin from it.

```text
/plugin marketplace add uxgnod/claude-plugins
```

## Plugins

| plugin | install | what it does |
| ------ | ------- | ------------ |
| [**memos**](memos/) | `/plugin install memos@dx-plugins` | Manual, local-first, git-synced card notes. `/memos:add`, `/memos:ask`, `/memos:review`. |

## Layout

```
claude-plugins/                    # this marketplace repo
├── .claude-plugin/
│   └── marketplace.json           # catalog: lists each plugin and its source
└── memos/                         # one plugin (source: "./memos")
    ├── .claude-plugin/plugin.json
    ├── lib/  commands/  references/
    └── README.md
```

Adding a plugin later = a new subdirectory plus one entry in `marketplace.json`.

— maintainer: Dx
