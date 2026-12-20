# Interface, input, camera and audio

## Interface and controls

Map each screen to loading, available, pending, rejected, empty and recovered states as applicable. Keep replicated data separate from render state. Stale responses must not overwrite new selections. Rebind cleanly after respawn. Preserve selection during list changes and virtualize long collections when profiling warrants it. Build chat features on `TextChatService` rather than the legacy chat system.

Use available screen space, safe insets, anchor points, layout order, constraints and measured text bounds. Keep changing values in live localized text. Verify actual alpha bounds before aligning hit targets. Use equal scaling for icons. For nine-slice panels measure the protected corners in the original texture and verify the stretch region contains no important detail. Check narrow screens, wide screens, long translations, enlarged text and low contrast. Share styles through `StyleSheet` rules instead of copying properties onto each instance, and check which styling features (per-corner rounding, shadows, glows, transitions) the project's Studio version supports before imitating them with extra images.

Define actions independent of device. The Input Action System (`InputContext`, `InputAction`, `InputBinding`) declares an action once with bindings per device; prefer it for new controls where the project's Studio version supports it. Bind and unbind for keyboard, touch and gamepad as appropriate. Respect consumed input, text entry, focus, modal stacking and device switching. Verify focus traversal, back behavior, disabled controls, release outside a target and lost input on interruptions. Provide noncolor feedback, readable motion and reduced-motion settings.

## Camera and sound

Determine camera ownership, update phase, collision behavior, transitions and restoration after interruption. Use frame-rate-independent damping, keep the subject readable and prevent conflicting changes to field of view or mouse state. Bound camera shake and flashing.

Distinguish local cues from positional sounds. Set listener, rolloff, attenuation, bus routing, concurrency and priority from gameplay needs. Check asset permissions, load failures, looping seams, clipping, privacy and mute settings. Avoid duplicate predicted and replicated cues. Clean up voices on both completion and cancellation. Check mobile speakers, headphones and muted play.
