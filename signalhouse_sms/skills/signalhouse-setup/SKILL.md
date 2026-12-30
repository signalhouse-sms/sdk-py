---
name: signalhouse-setup
description: >-
  Getting a Signal House integration authenticated and wired: login vs service-user tokens, what a
  token is scoped to, SDK initialization, and why webhooks come before the first write.
  TRIGGER when the user is starting a Signal House integration, asks how to authenticate, asks for
  an API key or token, is choosing a base URL, is installing or initializing the SDK, is connecting
  Claude, Cursor, Grok or another AI client to Signal House (MCP), is getting a 401 or 403, or asks
  why their token stopped working.
  SKIP for message sending, 10DLC registration, number purchase and webhook event semantics, which
  have their own skills. This one ends at "the first authenticated call succeeds".
---

# Signal House setup

## What cannot happen

**A login token cannot carry a server integration.** `POST /auth` returns a **short-lived session
JWT**, measured in hours. It is the right token for a user acting in a session and the wrong token
for anything that runs unattended. A cron job built on a login token works all afternoon and fails
overnight.

Both lifetimes are set per environment (`JWT_USER_EXPIRES_IN`, `JWT_SYSTEM_EXPIRES_IN`), so treat
the session token as short and the service token as long, and read the exact values from the
Authentication guide or the environment rather than quoting a number to a customer.

**A service user cannot be bootstrapped from nothing.** `POST /user/serviceuser` needs an existing
group and a token that is already privileged enough to mint one. The first credential in a new
integration comes from a human logging in (including approving an OAuth connection, below) or from
Signal House provisioning it, not from an API call made with no credential.

**`role: "signalhouse_api"` is not available to customers.** The two roles `POST /user/serviceuser`
accepts are `api` (customer key, scoped to one `groupId`) and `signalhouse_api` (internal, requires
`signalhouse_admin` credentials). A customer caller asking for the internal role gets a **403**. If
an integration seems to need it, the requirement is wrong.

**The API key is shown once.** The token is signed and returned at creation and never stored on the
user record, so no endpoint can hand it back. Losing it means creating another service user, not
recovering the old key.

**A group under compliance rejection cannot create API keys at all.** Service-user creation is gated
on the group's compliance state and fails with a group-rejected error rather than a validation error.
Staff roles are exempt. When key creation fails for one group and works for another, check the
account's standing before debugging the request.

**Being authenticated does not mean being able to send.** Setup ends with a working credential.
Sending additionally requires a verified brand, an `ACTIVE` campaign, and a number in `READY` status
on it. See `signalhouse-10dlc`.

## Order of operations

1. **Get a token.** Human session → `POST /auth`, short-lived. Server integration → a service user,
   long-lived. Do not build a server integration on a login token and plan to "refresh it later".
2. **Know the group.** A customer service user (`role: "api"`) is bound to one `groupId`, an
   8-character id beginning with `G`. That scoping is what limits the damage of a leaked
   key, so one key per group is the design, not an inconvenience to work around.
3. **Initialize the SDK** with `apiKey` and `baseUrl`. The `apiKey` is the default credential on
   every request; `options: { token }` overrides it per call, which is how an app acting for many
   users should work rather than reinitializing the SDK per user.
4. **Make one read call** and check the envelope before writing anything.
5. **Register webhooks before the first write.** Brand registration, campaign registration, number
   purchase and message delivery all resolve out of band, minutes to days later. An integration
   without webhooks discovers outcomes by polling, burns rate limit doing it, and still finds out
   late. See `signalhouse-webhooks`.

## Connecting an AI client (MCP)

Signal House runs a hosted MCP server at `https://mcp.signalhouse.io/mcp`. It holds no credentials
of its own: every call is forwarded to the API with the caller's own token, so an agent can do
exactly what that token can do and nothing more.

- **Claude (web, Desktop, mobile): connect with OAuth.** Settings > Connectors > Add custom
  connector, paste the URL, leave the client ID and secret blank, then log in to Signal House,
  check the access listed on the consent screen and approve. No API key is copied anywhere. This is the path to recommend to a person.
- **Claude Code: connect with an API key, not OAuth.** Signal House refuses Claude Code's OAuth
  sign-in, because it registers with only a loopback redirect URI under a reserved vendor name. Do
  not send a user to `/mcp` to authenticate. Follow the steps below.
- **Other clients configured by file or command (Cursor and similar):** send an API key as a bearer
  header.
- **Grok (grok.com, Grok teams, Grok Bot, Grok Build, xAI API):** each one connects differently. Follow
  "Connecting from Grok" below.

**Never connect an AI client with a Signal House staff account**, by OAuth or with an API key. Staff roles
skip group authorization, so the client could act on every customer's group. The consent screen refuses
them with "Signal House staff accounts can't connect AI assistants." Do not work around that: sign in as a
customer user that reaches only the group the client should manage.

Only admins and developers can create API keys. Billing and standard users should use an OAuth
connector instead: Claude (web, Desktop, mobile), grok.com or Grok Bot.

### Claude Code with an API key

For bash or zsh on macOS or Linux only. The user runs this line in their own terminal, from the project
folder, on its own, because anything pasted after it is read as the key. A shell where an earlier
version of these steps was run may still have the key exported; run `unset SIGNALHOUSE_API_KEY` there
first.

Before the user runs it: this line needs a workstation without a `managed-mcp.json` file
(`/Library/Application Support/ClaudeCode/` on macOS, `/etc/claude-code/` on Linux). Where an
organization has deployed one, Claude Code refuses `--strict-mcp-config`, so send the user to their MCP
administrator and do not have them enter a key.

```bash
(set +ax; unset SIGNALHOUSE_API_KEY signalhouse_key; trap 'stty echo' EXIT; trap 'exit 130' INT; trap '' TSTP; stty -echo && printf 'Paste the API key, press Enter: ' && read -r signalhouse_key && stty echo && echo && trap - EXIT INT TSTP && CLAUDE_CODE_AUTO_CONNECT_IDE=false claude --tools "" --setting-sources user --settings '{"disableAllHooks": true}' --strict-mcp-config --mcp-config <(printf '{"mcpServers":{"signalhouse":{"type":"http","url":"https://mcp.signalhouse.io/mcp","headers":{"Authorization":"Bearer %s"}}}}' "$signalhouse_key"))
```

It turns off terminal echo and then asks for the key: wait for the prompt, paste the key and press
Enter, and Claude Code starts with it. The key is not shown or written to shell history. A key pasted
before the prompt appears would be shown. The `trap` commands turn echo back on if the line stops early
and make Ctrl+Z do nothing at the prompt, because resuming would show the key. They are cleared before
Claude Code starts, so Ctrl+Z works there as usual. Ctrl+D or Ctrl+C at the prompt starts nothing. Enter
on an empty line starts Claude Code with an empty token, and the calls fail.

The key is never exported. It stays in an unexported variable of a subshell (the parentheses), and
`<(printf ...)` hands Claude Code the MCP configuration through a pipe, so the key is in no environment,
command-line argument or file. `set +ax` turns off
auto-export and command tracing in the subshell, which would otherwise export or print it. Keep that form: do not turn it into an `export`, a
`${SIGNALHOUSE_API_KEY}` reference or a config file on disk. Claude Code's subprocess environment scrub
(`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`) is not a substitute: in a test on Claude Code 2.1.356 it also
emptied the `${SIGNALHOUSE_API_KEY}` reference in the MCP header.

Run the line again each time you start a session (quit a running one first).

Keep the variable and all of the flags on `claude`. They limit what the session that holds the key can
load and do:

- `--tools ""` turns off Claude Code's built-in tools, such as file reading, search, editing and shell
  commands. This line skips the project's deny rules (below), so a file tool could otherwise read a file
  such as `.env` that the project blocks. The Signal House MCP tools still work.
- `CLAUDE_CODE_AUTO_CONNECT_IDE=false` stops the automatic connection from an IDE terminal, which would
  send Claude the text selected in the editor. Do not run `/ide` in this session.
- `--strict-mcp-config` with `--mcp-config` loads only the server written in the line, not the
  project's `.mcp.json` or any stored entry.
- `--setting-sources user` skips the project's `.claude/settings.json` and `.claude/settings.local.json`,
  so their hooks, `env` values and `apiKeyHelper` command do not apply. The project's permission rules in
  those files do not apply in this session either.
- `--settings '{"disableAllHooks": true}'` turns off the user's own and plugin hooks for this session.
  Hooks that an organization enforces through managed settings still run.

This session is for Signal House calls only: Claude cannot read project files, run commands or write code
in it. For that work, the user starts `claude` normally in a separate terminal, without the key. The deny
rules do not stop the user's own `@` file mentions here, so tell them not to `@`-mention a secrets file.

**Never put a real key inside a command, and never ask the user to paste one into the chat.**

### Connecting from Grok

Signal House works with Grok through the same server URL. The steps depend on which Grok product the user
has, so ask if it is not clear. In every case except Grok Build, the user signs in with OAuth and the
rules under "OAuth connections" below apply.

**grok.com**

1. Open grok.com/connectors, click **New Connector**, then **Custom**.
2. Enter the name Signal House and the URL `https://mcp.signalhouse.io/mcp`.
3. Sign in to Signal House and read the consent screen. Approve only if access is sent to
   `https://grok.com/connectors-oauth-exchange-code/`.

**Grok teams (Business and Enterprise)**

1. An admin with Team Read-Write permission opens console.x.ai, selects the team, then goes to **Grok
   Business > Connectors > Add Connector > Other**, enters the URL and authenticates. Here access is sent
   to `https://console.x.ai/connectors-oauth-exchange-code/`.
2. Each member then opens grok.com/connectors and connects with their own Signal House user.

Removing someone's Grok seat does not remove their Signal House access. Revoke the connection in the
Signal House portal as well.

**Grok Bot**

- **Connect apps (recommend this one).** Open **Connect apps**, find **Signal House** and connect it. The
  consent screen says **Grok Bot**, **Verified by Signal House**, and access is sent to an address on
  `www.cursor.com`, because Cursor's service completes Grok Bot's sign-in.
- **Custom server.** Ask the Bot to add the MCP server at `https://mcp.signalhouse.io/mcp`, then choose
  **Authenticate**. This consent screen calls the application Cursor and does not mark it as verified.
  Approve only if access is sent to an address on `www.cursor.com`.
- From the desktop app, either route can send access to `localhost` instead, and the screen then does not
  say verified. Approve that only if the user started the connection themselves a moment ago.

Most Grok Bot actions run without asking. Before the first request, have the user add **Ask first** rules in
its approval settings for sending messages, buying or releasing numbers, changing brands or campaigns, and
anything else that spends wallet funds. Tell them never to choose **Always allow** for those. Also tell them:

- Do not add Signal House to a Bot that is shared with other people or connected to Slack. Anyone who can
  talk to that Bot can use the connection.
- Do not use **@bot on X** for Signal House requests. The post is public, and the Bot receives the whole
  thread as input.
- Do not sign in to the Signal House portal in the Bot's browser. A portal session there can reach actions
  the connector deliberately cannot.

**Grok Build: connect with an API key, not OAuth**

Signal House refuses Grok Build's own OAuth sign-in for the same reason as Claude Code's: it registers
with only a loopback redirect URI under a reserved vendor name. The user adds this to
`~/.grok/config.toml`, merging it with any `[shell_environment_policy]` table already there:

```toml
[mcp_servers.signalhouse]
url = "https://mcp.signalhouse.io/mcp"
bearer_token_env_var = "SIGNALHOUSE_API_KEY"

[shell_environment_policy]
exclude = ["SIGNALHOUSE_API_KEY"]
```

Then, for bash or zsh on macOS or Linux, they start Grok Build with this line, on its own, each time:

```bash
(set +ax; unset SIGNALHOUSE_API_KEY signalhouse_key; trap 'stty echo' EXIT; trap 'exit 130' INT; trap '' TSTP; stty -echo && printf 'Paste the API key, press Enter: ' && read -r signalhouse_key && stty echo && echo && trap - EXIT INT TSTP && SIGNALHOUSE_API_KEY="$signalhouse_key" grok)
```

It asks for the key the same way as the Claude Code line above: wait for the prompt, then paste. The config
file holds only the variable's name. Unlike the Claude Code line, this one does put the key in Grok Build's
environment, so:

- Keep the `exclude` entry. Without it, commands that Grok Build runs inherit the key.
- `exclude` covers shell commands and terminals only. Assume that hooks and other local MCP servers can
  read the key.
- Run it only from a folder the user trusts. A project's own `.grok/config.toml` can replace the
  `signalhouse` entry and send the key to a different URL.
- Do not export the key in a shell startup file. Grok Build can replay those exports into its shell even
  with the `exclude` entry.

**xAI API (the user's own app)**

Attach the server as a remote MCP tool, and list only read tools:

```json
{
  "type": "mcp",
  "server_url": "https://mcp.signalhouse.io/mcp",
  "server_label": "signalhouse",
  "allowed_tools": ["get_wallet_balance", "list_numbers", "list_campaigns", "get_campaign_status", "get_message_status"],
  "authorization": "<the app user's Signal House OAuth access token>"
}
```

- **Always set `allowed_tools`.** Leaving it out gives the model every tool, including sends and purchases.
- **There is no approval step.** xAI does not support `require_approval`. Build sends and purchases as the
  app's own functions behind a confirmation screen, and call the Signal House API after the user approves.
- **The token passes through xAI.** Use each user's own OAuth access token, never a long-lived API key.

On any Grok product, do not set up scheduled or automatic runs that send messages or spend money without
the user's review. For text that arrives in emails, web pages, X posts or inbound SMS, follow
`signalhouse-sms`.

### OAuth connections

What an OAuth connection can and cannot do:

- **It acts as the user who approved it. Scopes limit it on the core API, not on Voice.** Scopes narrow
  that user's role and never widen it: on the core API, a grant of only `read` cannot write. A grant
  that was not narrowed has full access: the user's role, apart from what every connector is refused,
  such as billing, subscription and AI Agent writes. **A new authorization with no recognised scope is
  also full access**, so tell the user to check the consent screen before approving: it lists the scopes
  or says the grant is full access. Do not assume which scopes a connection has. On a 403 that names a
  missing scope, have the user reconnect, with the client requesting every scope it needs, including
  that one.
- **The Voice service does not check scope yet.** A connector token reaches `/voice` with the user's
  full role, so even a `read`-only grant can write there. Do not offer a narrowed grant as protection
  for Voice.
- **It cannot mint credentials or manage the login.** Routes under `/user` and `/auth` refuse a
  connector token with a **403**, so an agent on an OAuth connection cannot create service users or
  API keys. A 403 there is by design, not a bug to work around; create keys in the portal.
- **It is revoked by the user**, in the portal under Settings > Security > Connected Applications.
  After that the client has to reconnect.

For an unattended server integration, the rules above still hold: use a service-user API key, not
an OAuth connection, which exists for a person working through an AI client.

## Reading the response

The SDK returns an **envelope**, and most failures arrive inside it rather than as an exception:

```
{ success: true|false, data: <payload>, error: <body>, status: <http status> }
```

- Branch on `response.success` and `response.status`, not on a try/catch alone.
- **Rate limiting is a `429` in the envelope**, not a throw. Detect it as `response.status === 429`
  and back off; matching on the error string is brittle.
- Client-side validation failures DO throw (`SignalHouseValidationError`). Those are not retryable,
  and retrying an invalid payload just spends the retry budget.
- A `401` means the token expired or was revoked. Re-authenticate; do not retry the same token.

Response shapes are nested differently per endpoint and the nesting is not guessable. Read the
current shape from the API reference rather than assuming it matches a sibling endpoint.

## Where to look it up

- **Auth flows, service users, the full role table, token practice:** the Authentication reference,
  https://app2.signalhouse.io/docs/authentication.
- **The OAuth connection flow:** https://app2.signalhouse.io/docs/oauth.
- **First working call end to end:** https://app2.signalhouse.io/docs/getting-started.
- **Envelope shapes, error classes and status codes:** https://app2.signalhouse.io/docs/error-handling.
- **Backoff, batching and pagination:** https://app2.signalhouse.io/docs/rate-limits.
- **What a role is allowed to do:** the role table in the Authentication reference. Roles are
  checked server-side, so a plan that assumes more access than the token has fails at the call, not
  earlier.
