---
description: Tək söz yaz — Claude nə istədiyini anlayıb uyğun skill-i seçsin (video, motion, ui, ux, gif, art, tema, logo)
argument-hint: <tək söz və ya qısa istək>
---

The user typed a short creative request: "$ARGUMENTS"

Work out which domain it belongs to and act on it:

| Domain | Typical words (az / tr / en / ru) | Skill to load |
|---|---|---|
| Video montaj | montaj, video, kəs, reels, tiktok, subtitr, altyazı, musiqi, монтаж | `video-montaj` (+ `remotion-captions` for auto subtitles) |
| Motion dizayn | motion, animasiya, animasyon, intro, outro, keçid, анимация | `remotion-best-practices` / `remotion:remotion-best-practices` |
| UI | ui, dizayn, sayt, landing, dashboard, arayüz, дизайн | `frontend-design` |
| UX | ux, audit, usability, istifadəçi, a11y, wireframe | `ui-ux-audit` |
| GIF | gif, emoji, stiker | `slack-gif-creator` |
| Art | art, sənət, generativ, p5, poster, naxış | `algorithmic-art` |
| Tema | tema, rəng, palitra, font, brend | `theme-factory` |
| Logo | logo, loqo, ikon | `frontend-design` (+ Remotion if animated) |

Load the matching skill with the Skill tool first. If the word fits several domains, choose the
most likely one and say which in one line. Ask at most one question, and only if an essential
input (source file, text, size) is missing. Reply in the user's language.
