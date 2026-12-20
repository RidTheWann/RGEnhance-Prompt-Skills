# Verify in Studio through MCP

Roblox Studio includes an MCP server that lets an agent read the place, edit scripts, run Luau, start a playtest, drive the character and capture the screen. The tool names below are those documented for Studio in December 2026. Tools change between Studio releases: compare this list with the tools your client actually exposes, and treat a missing tool as unavailable rather than substituting another one.

## Connect and choose the target

- Enable the server in Studio's Assistant: open its menu, choose Manage MCP Servers and turn on Studio as an MCP server. A connected client shows as a green indicator there.
- Connect the client with Studio's quick connect where it lists the client, or register a stdio server that runs `cmd.exe /c %LOCALAPPDATA%\Roblox\mcp.bat` on Windows or `/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP` on macOS. Restart the client after changing its configuration.
- Call `list_roblox_studios` first. Every tool call names one Studio instance by its `studio_id`. Each instance has one place open at a time, and an instance can get a new ID after `close_place`, so list again after closing a place.
- A connected client can read and modify any place Studio can open, not only the one on screen. Connect only clients the user trusts, and keep the work inside the place the user named.

## Tools and what they can change

| Group | Tools | Effect |
| --- | --- | --- |
| Session and state | `list_roblox_studios`, `get_studio_state` | Read only. The state shows whether a playtest runs and which data models (Edit, Client, Server) are available. |
| Data model | `search_game_tree`, `inspect_instance` | Read only. Search by path, class or keyword with a depth limit; inspect one instance's properties, attributes and children. |
| Scripts | `script_read`, `script_search`, `script_grep`, `multi_edit` | The first three read. `multi_edit` applies several edits to one script in the Edit data model and creates the script if the path does not exist. |
| Luau | `execute_luau` | Runs code in the Edit, Client or Server data model and returns the result or error. It can change anything that code can change. |
| Playtest | `start_stop_play`, `get_console_output`, `screen_capture` | Starts or stops a playtest, reads the Output log, captures the viewport (screenshots by default; video during a playtest when motion matters). |
| Player input | `character_navigation`, `user_keyboard_input`, `user_mouse_input` | Move the character, send keys or text, click, scroll or wait, aimed at instances or screen positions. They act on the running playtest. |
| Places | `list_place`, `open_place`, `save_place`, `close_place` | `list_place` works from the start page. `save_place` creates a new place version or saves the file and does not publish. `close_place` shows Studio's save prompt for unsaved changes and waits up to 60 seconds for the user. |
| Assets | `search_asset`, `insert_asset`, `upload_image`, `store_image` | Search the Creator Store and inventories, insert by asset ID, upload images to Roblox, or load a local image for other tools. |
| Generation | `generate_mesh`, `generate_material`, `generate_animation`, `generate_avatar`, `generate_procedural_model`, `wait_job_finished` | Create new content in the place. Animation generation targets R15 rigs, up to 10 seconds. |
| Help | `http_get`, `skill`, `subagent`, `submit_feedback` | Fetch allowed Roblox documentation, read Studio's built-in guidance, start an `explore` or `playtest` subagent, or send a report about a failing tool to Roblox. |

## Write authority

Reading and observing fit any verification request. Changes need the request to cover them, because they alter the user's place, assets or account.

1. Read before writing: confirm the place, the data model and the current state with `get_studio_state`, `search_game_tree` and `script_read`.
2. Edit through the project's source of truth. When scripts sync from files, edit the files and let the sync carry the change; a `multi_edit` on the Studio copy can be overwritten by the next sync, or overwrite the file. Confirm the sync direction first.
3. Treat any `execute_luau` that creates, moves, deletes or sets instances as an edit. Say what it changes before running it, and prefer read-only queries for checks.
4. Save with `save_place` only when the user wants the change kept, or before `close_place` when they asked to close. Opening or closing places changes the user's session, so do it only on request.
5. Asset, upload and generation tools create content that persists outside the conversation. Use them when the request asks for new assets, and report every asset ID they produce. Uploading local files sends them to Roblox, so it needs the user's explicit go-ahead.
6. Playtests in Studio read and write the place's real data stores when Studio access to API services is enabled in Game Settings. Check that setting before testing saves or purchases, and use a separate test place or isolated keys.
7. If you send `submit_feedback`, tell the user each time and stop when they ask; keep project code, personal data and credentials out of it.

## Verification loop

1. Baseline: read the relevant scripts and instances, note the last Output line, and capture the screen if the result is visual.
2. Change: apply the edit through the source of truth, then read the changed lines back with `script_read`.
3. Play: start with `start_stop_play` and confirm the mode with `get_studio_state`.
4. Act: drive the player action with the input tools, using the same steps a player would.
5. Observe on both sides: query the authoritative state with `execute_luau` in the Server data model and the player's view in the Client data model; read new errors with `get_console_output`; capture the visible result with `screen_capture`.
6. Stop: end the playtest with `start_stop_play` and confirm with `get_studio_state`. Restore anything the test changed.
7. Report each result with the tool, data model and step it came from. One playtest client cannot show what another player sees: for late joiners or remote visibility, run a multi-client test and record which client produced each observation.
