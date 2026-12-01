# Claude skill-ləri və komandaları (yaradıcı işlər)

Tək söz yaz — Claude nə istədiyini özü anlayır və uyğun skill-i yükləyir.
Bunu `.claude/hooks/intent-router.js` edir (UserPromptSubmit hook): 4 sözə qədər qısa
mesajda açar söz tapanda Claude-a hansı skill-i yükləməyi deyir. Uzun mesajlara toxunmur.

| Yaz (az / tr / en / ru) | Nə olur | Skill |
|---|---|---|
| `referans`, `nümunə`, `analiz`, `bənzər` | Referans videonu kadr-kadr analiz + orijinal yenidən qurma | `reference-video` |
| `montaj`, `video`, `reels`, `subtitr`, `kəs` | Video montaj (ffmpeg) | `video-montaj` |
| `motion`, `animasiya`, `intro`, `outro` | Motion dizayn (Remotion) | `remotion-*` |
| `ui`, `dizayn`, `sayt`, `landing`, `dashboard` | UI dizayn | `frontend-design` |
| `ux`, `audit`, `a11y`, `usability` | UX audit + düzəlişlər | `ui-ux-audit` |
| `gif`, `emoji`, `stiker` | Animasiyalı GIF | `slack-gif-creator` |
| `art`, `generativ`, `poster`, `p5` | Generativ sənət | `algorithmic-art` |
| `tema`, `rəng`, `palitra`, `font` | Rəng/şrift teması | `theme-factory` |
| `logo`, `ikon` | Logo (SVG) | `frontend-design` |

Slash komandalar: `/referans <video>`, `/yarat <söz>`, `/montaj`, `/motion`, `/ui`, `/ux`, `/gif`, `/art`, `/tema`, `/logo`.

## Keyfiyyət standartı

Bütün yaradıcı işlər `.claude/CREATIVE_STANDARD.md`-ə tabedir (CLAUDE.md onu yükləyir): hər inputu tam
araşdır, təxmin yox ölç, nəticəni kadr-kadr yoxla, problemləri təhvil verməzdən əvvəl düzəlt.

## Referans video analizi

`reference-video` skill-i iki skriptlə işləyir:

- `scripts/analyze_reference.py` — hər kadrı açır: kəsimlər (kadr dəqiqliyi ilə), fade-lər, kadr uzunluqları,
  hərəkət tipi, rəng palitrası, səs ritmi (onset + BPM), hansı kəsimlərin ritmə düşdüyü, LUFS; hər kadr üçün
  kontakt vərəqləri.
- `scripts/measure_motion.py` — bir elementi kadr-kadr izləyir və real easing əyrisini tapır
  (easeOutCubic, spring və s.), mövqe/miqyas və tutma (hold) kadrlarını ölçür.

Hər ikisi məlum cavabı olan test videoları ilə yoxlanılıb (kəsim vaxtları, fade, 120 BPM, easeOutCubic).

## Mənbələr

- `frontend-design`, `algorithmic-art`, `theme-factory`, `slack-gif-creator` —
  [anthropics/skills](https://github.com/anthropics/skills) @ e4bb5d9, Apache-2.0 (hər qovluqda `LICENSE.txt`).
- `remotion-*` — [remotion-dev/skills](https://github.com/remotion-dev/skills). Repoda lisenziya faylı
  olmadığı üçün commit edilmir; sessiya başlayanda `.claude/install-remotion-skills.sh` onları yerli
  quraşdırır (gitignore-dadır).
- `video-montaj`, `ui-ux-audit`, router və komandalar — bu repo üçün yazılıb.
