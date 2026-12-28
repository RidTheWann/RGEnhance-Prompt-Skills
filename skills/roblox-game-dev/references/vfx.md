# Real-time VFX

For a skill, an ultimate or an effect whose look matters most, use roblox-vfx when it is available. It has painted textures, ready kits and picture tests. The notes below cover integration in a game.

Start from the gameplay information the effect must convey, camera distance, visibility duration and acceptable occlusion. Map anticipation, decisive event and decay to the actual action clock. Keep the important silhouette and target indicator readable under overlapping effects and reduced quality settings.

## Choose and compose

- Use transient particle bursts for discrete emissions, continuous emission for sustained states, trails for path history and beams for paired attachments. Use mesh geometry only where volume or silhouette requires it. Confirm attachment orientation, local versus world motion, texture aspect, sorting and near-camera behavior.
- Separate shape, timing, value and color. Stage the most important contrast at the intended event. Align envelope, lifetime, size, transparency, velocity, drag, acceleration and lighting response. Check disabled bloom, bright skies and dark surfaces. Do not encode team or danger solely in hue.
- For flipbooks verify source frame order, grid, frame count, playback mode, transparent padding and bleed at reduced resolution. Match the grid to the current Studio-supported layouts. Inspect first and last frames, row transitions and loop seams. Confirm alpha handling before changing blend or emission settings.

## Runtime control

Drive cosmetic playback on clients from bounded, validated event data. Use world transforms or stable IDs when streaming may remove an attachment. Skip expired events or seek to the correct phase. A client visual must never decide damage or grant a reward. Cancel scheduled emissions with ownership tokens.

Estimate continuous live particles from rate × mean lifetime and add simultaneous bursts. Profile screen coverage, overlapping transparent layers, texture memory, lights and spawn spikes on lower-end devices. Cull by relevance and distance. Reduce expensive layers first while preserving telegraphs. Disable emission before recycling, wait for residual lifetimes or clear deliberately, reset every modified property and disconnect listeners. Test rapid reuse and cancellation with delayed callbacks. To review timing in a playtest, capture video with Studio's `screen_capture` tool where an agent has it, and compare the frames with the action clock.
