# Running it

`~/.hermes` below means your Hermes home directory. If you set `HERMES_HOME`, for example in a container, use that path.
A named profile has its own home, and with it its own bottles.

## Where the data is

Everything is in `~/.hermes/plugin-data/beverages/`, outside the plugin itself, so updates and reinstalls do not touch it.

| Path | Content |
|---|---|
| `beverages.db` | SQLite database |
| `backups/YYYY-MM-DD.db` | One copy per day |

The directory can only be read by the user that runs Hermes.

## Hermes in Docker

In the official Docker image, the Hermes home is `/opt/data`. Put `docker exec <container>` in front of every `hermes`
command, for example:

```bash
docker exec <container> hermes plugins install Marlon154/hermes-beverages --enable
```

`hermes` commands run as the right user by themselves. Other commands, such as `cp` and `mv`, would run as root, and Hermes
could then not write to the files. For the restore steps below, open a shell as the user `hermes` first:

```bash
docker exec -it -u hermes <container> bash
```

## Backups

`hermes beverages setup` creates one Hermes cron job. It runs every day at 04:10, without a language model, so it costs
nothing.

- It copies the database with SQLite's own backup function, checks the copy, and keeps the newest 14.
- If everything went well, there is no message.
- If a backup fails, Hermes sends you a message. Older copies stay as they are. The message only names the job; the reason
  is in the job's output:

  ```bash
  hermes cron runs <id>
  ```

Failures go to Hermes' home channel. **Without a home channel, no message is sent.** To choose a target, use any that
`hermes cron create --deliver` accepts:

```bash
hermes beverages setup --deliver whatsapp --time 03:30 --timezone Europe/Berlin
```

If the job exists already, `setup` changes nothing. To change the time or the target, find the job's id and edit it.

```bash
hermes cron list --all
```

```bash
hermes cron edit <id> --deliver telegram
```

To make a backup now, for example before you try something. It replaces the copy of today.

```bash
hermes beverages backup
```

The copies are on the same disk as the database. **They protect against mistakes, not against a broken disk.** Include
`plugin-data/beverages/` in your normal server backup.

### Restore

Hermes can keep running. Just do not change any bottles until you are done.

1. Go to the data directory and choose a copy. In Docker, open a shell as the user `hermes` first, see
   [above](#hermes-in-docker), and use `/opt/data/plugin-data/beverages`.

   ```bash
   cd ~/.hermes/plugin-data/beverages
   ```

   ```bash
   ls backups
   ```

2. Copy it here under a new name. Replace the date.

   ```bash
   cp backups/2026-06-01.db restored.db
   ```

3. Put the current database aside, together with files SQLite may have left next to it, and put the copy in its place.

   ```bash
   mkdir damaged
   ```

   ```bash
   mv beverages.db* damaged/ && mv restored.db beverages.db
   ```

4. Reload the Beverages page and check your bottles. Then you can delete `damaged`.

   ```bash
   rm -r damaged
   ```

If you do not want to lose the copy of today, save it somewhere else as well: the next backup on the same day replaces it.

## Update

```bash
hermes plugins update beverages
```

```bash
hermes gateway restart
```

`hermes plugins list` shows the installed version, and the [changelog](../CHANGELOG.md) what changed. Hermes installs the
newest commit on `main`. To stay on a certain release, install its full commit id, which is on the
[releases page](https://github.com/Marlon154/hermes-beverages/releases):

```bash
hermes plugins install Marlon154/hermes-beverages --ref <commit id> --enable
```

The database is upgraded on first use. An older plugin version refuses a newer database instead of damaging it.

## Switching off `drinks`

If you used an older plugin or skill called `drinks` for the same thing, switch it off. Otherwise the agent has two tools
for your bottles, and some of them end up in the wrong place. The plugin and the skill have separate switches. Neither
step deletes anything.

1. Look whether they are there.

   ```bash
   hermes plugins list
   ```

   ```bash
   hermes skills list
   ```

2. Switch off the plugin. Its files stay in `plugins/drinks`, and its data stays where it is.

   ```bash
   hermes plugins disable drinks
   ```

3. Switch off the skill. The command opens a menu: press Enter for all platforms, press Enter again for individual skills,
   go to `drinks` with the arrow keys, untick it with the space bar, and press Enter.

   ```bash
   hermes skills config
   ```

   In Docker, this menu needs `docker exec -it <container> hermes skills config`.

4. If `drinks` has a daily job, pause it. `hermes cron resume <id>` brings it back.

   ```bash
   hermes cron list --all
   ```

   ```bash
   hermes cron pause <id>
   ```

5. Restart Hermes, and start a new chat. Chats that are already open may still know the old tools.

   ```bash
   hermes gateway restart
   ```

Your old bottles are not imported. Show the agent the old list and ask it to add them here, or add them on the page.
`hermes plugins enable drinks` and the same menu switch both on again.

## Remove

```bash
hermes plugins remove beverages
```

Your bottles stay in `plugin-data/beverages/`. Also remove the backup job, or it fails every day.

```bash
hermes cron remove <id>
```

## Privacy and security

- The API needs a Hermes login. Everyone who can log in to this Hermes sees the same bottles; there are no separate users.
- What you say by chat goes to the language model you configured, and so does what the agent looks up. Bottles that you
  only handle on the page never reach a model.
- The database and the backups are not encrypted. Use disk encryption if you need it.
- The plugin makes no network requests of its own.

## Troubleshooting

**Beverages is not in the sidebar.** The page has its own switch, in every browser: Webapp → Hermes Market → Plugins →
Installed → Beverages. `hermes plugins enable` only switches on the tools and the API.

**The address opens the home page.** The Webapp's addresses have the `#` first: `/#/beverages`. The same happens with the
right address while the page is switched off in this browser.

**There is no page in the dashboard on port 9119.** Hermes has two web interfaces. The old dashboard is being removed from
Hermes. This plugin's page is in the Webapp, which the gateway serves on port 9120 by default. If a reverse proxy stands in
front, it must point to the Webapp.

**"The bottles could not be loaded", with 404.** The API is not loaded yet. Run `hermes gateway restart`, and check that
`hermes plugins list` shows `beverages` as enabled.

**"The inventory could not be read or saved."** The database is damaged, or Hermes may not write to it. Run
`hermes beverages backup`, which prints the reason. For a damaged database, see [Restore](#restore). If you copied files in
Docker as root, give them back to the user `hermes`.

**The agent does not use the tools.** Start a new chat, because an open chat keeps the tools it started with. Check
`hermes plugins list`, and [switch off `drinks`](#switching-off-drinks) if you had it.

**The page is empty, but the agent knows bottles.** They belong to another profile. The page shows the bottles of the
profile whose chat you opened last.

**No message arrives when a backup fails.** Run `hermes cron list` and look at the last run and the target. `origin` means
Hermes' home channel, so one must be set.
