# UNMAPPED — 90-second demo voiceover script

> Recorded twice. Final cut goes in the deck (slide 9 background or as standalone embed).
> Beats keyed to BRIEF.md §12. Word counts tuned to ~150 words/min narration.

---

## Beat 1 — Cold open (0:00 – 0:15)

**[Screen: empty input box, cursor blinking. The four messy lines type on screen, one per second.]**

```
fix phones 5 yrs
speak twi eng fr
help aunt shop whatsapp
learn python youtube
```

> **VO:** "This is Amara. Twenty-two, outside Accra, Ghana.
> She fixes phones, sells through WhatsApp, taught herself Python on YouTube.
> To the formal economy — she's invisible."

---

## Beat 2 — The passport materializes (0:15 – 0:40)

**[Screen: hit Submit. Cards animate in.]**

> **VO:** "Real skills, with verbatim evidence."

**[Click on the 'Mobile device repair' skill. Evidence popover opens, highlighting the source span.]**

> "Click any skill — see the exact words it came from."

**[Cut to RiskBreakdown panel: 5 tasks, each with risk band and weight.]**

> "Task-level automation risk — calibrated for Ghana, not borrowed from the US.
> Weighted exposure: thirty-eight percent."

**[Cut to OpportunityList: 3 ✅ feasible, 4 ⚠️ stretch, 5 ❌ unrealistic.]**

> "Real local opportunities, with one-line reasons. Not aspirational matching."

---

## Beat 3 — The country switch (0:40 – 1:05)

**[Screen: top-right country switcher. Click 'India rural'.]**

> **VO:** "Same person. Same input. Different country."

**[Highlight the ConfigPanel on the right: calibration factor flips 0.85 → 0.70. Currency flips ₵ → ₹. Languages flip en/tw/fr → en/hi/bho. Data sources update.]**

> "The config panel flips live. Calibration. Currency. Languages. Data sources."

**[OpportunityList re-renders: agri-input retailer, dairy aggregator, PMKVY training pathway appear; mobile-money agent disappears.]**

> "New opportunities surface — agriculture, dairy, training pathways.
> Risk recalibrates. Wages recalculate.
> Zero code changes. One YAML file."

---

## Beat 4 — Uncertainty + close (1:05 – 1:30)

**[Screen: scroll down to UncertaintyPanel.]**

> **VO:** "Honest about what it knows.
> Honest about what it doesn't.
> Honest about what would make it better."

**[Three buckets visible: confident_about / unsure_about / missing_info.]**

> "This is infrastructure. Not an app.
> Open for any government, NGO, or training provider to deploy.
> For the six hundred million the formal economy can't see."

**[End card: UNMAPPED logo. URL.]**

> "**UNMAPPED.**"

---

## Recording notes

- **Length:** target 88–92 seconds. If over 95s, drop the 'real local opportunities, with one-line reasons' line in Beat 2.
- **Pacing:** leave 1–2s of silence between beats. Let the UI breathe.
- **Voice:** calm, slightly clipped. Avoid hype words ("amazing", "incredible", "revolutionary"). The data carries the weight.
- **Music:** none, or very low ambient. The country-switch beat (0:40–1:05) is the silence-and-clicks moment — no music.
- **Cuts:** hard cuts only between beats. No fades.
- **Capture:** record at 1080p, 30fps. Browser zoomed to 100%. Hide browser chrome (use Chrome's Reader / Zen). Mac native screen-record (Cmd-Shift-5 → Record Selected Portion) is fine.
- **Subtitles:** burn in English subtitles for accessibility — the words on screen and the VO should match the script verbatim.

## Pre-record checklist

- [ ] Backend running on `:8000`, `/health` returns 200
- [ ] Frontend running on `:3000`, both YAMLs validating
- [ ] Browser cache cleared, no extensions visible
- [ ] Window size: 1440×900 (so the right-side ConfigPanel is visible without scroll)
- [ ] Country switcher pre-set to **Ghana** (the cold open is Ghana-first)
- [ ] Demo input pre-typed and stored in clipboard for fallback
- [ ] OBS / QuickTime running at 30fps, audio levels checked
- [ ] Network panel closed, dev tools closed
- [ ] Take 1, take 2, take 3. Pick the cleanest. Don't over-edit.
