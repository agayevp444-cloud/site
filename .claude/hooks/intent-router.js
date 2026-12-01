#!/usr/bin/env node
// UserPromptSubmit hook: when the prompt is short (a word or a few words),
// detect the creative domain (video, motion, UI/UX, logo, GIF, art, theme...)
// and tell Claude which skill to load and how to read the request.
// Keywords cover Azerbaijani, Turkish, English and Russian.
// Prints nothing for long prompts or unknown words, so normal work is untouched.

const MAX_WORDS = 4;

const ROUTES = [
  {
    id: 'reference',
    words: ['referans', 'reference', 'ref', 'nümunə', 'numune', 'örnek', 'ornek', 'bənzər', 'benzer',
      'analiz', 'analyze', 'analyse', 'референс', 'пример'],
    skills: ['reference-video', 'then remotion-best-practices or video-montaj to build'],
    intent: 'analyze the reference frame by frame (cuts, timing, easing, type, color, beats) and recreate the technique with original content - never copy',
  },
  {
    id: 'video-edit',
    words: ['montaj', 'montage', 'video', 'videyo', 'kəs', 'kes', 'kesim', 'cut', 'trim',
      'reels', 'reel', 'shorts', 'tiktok', 'klip', 'clip', 'subtitr', 'altyazı', 'altyazi',
      'subtitle', 'caption', 'captions', 'səs', 'ses', 'audio', 'musiqi', 'müzik', 'muzik',
      'видео', 'монтаж'],
    skills: ['video-montaj', 'remotion-best-practices (or remotion:remotion-best-practices)',
      'remotion-captions (for subtitles)'],
    intent: 'video editing / montage: cut, trim, join, subtitle, resize for Reels/TikTok/Shorts, add music',
  },
  {
    id: 'motion',
    words: ['motion', 'moşn', 'moshn', 'animasiya', 'animasyon', 'animation', 'animate', 'intro',
      'outro', 'lottie', 'kinetic', 'transition', 'keçid', 'gecis', 'geçiş', 'titr',
      'анимация', 'моушн'],
    skills: ['remotion-best-practices (or remotion:remotion-best-practices)',
      'remotion-create (or remotion:remotion-create)', 'remotion-markup'],
    intent: 'motion design: animated intro/outro, kinetic typography, logo reveal, transitions rendered as video',
  },
  {
    id: 'ui',
    words: ['ui', 'interfeys', 'arayüz', 'arayuz', 'interface', 'sayt', 'site', 'website', 'landing',
      'səhifə', 'sehife', 'sayfa', 'dashboard', 'frontend',
      'dizayn', 'design', 'tasarım', 'tasarim', 'дизайн', 'сайт'],
    skills: ['frontend-design', 'theme-factory (when a ready palette is wanted)'],
    intent: 'UI design: build or restyle a page, landing, dashboard or component with a distinctive look',
  },
  {
    id: 'ux',
    words: ['ux', 'usability', 'istifadəçi', 'istifadeci', 'kullanıcı', 'kullanici', 'audit',
      'axın', 'akış', 'wireframe', 'persona', 'a11y', 'accessibility', 'əlçatanlıq',
      'erişilebilirlik', 'юзабилити'],
    skills: ['ui-ux-audit', 'frontend-design'],
    intent: 'UX: audit usability/accessibility, map user flows, wireframes, prioritized fixes',
  },
  {
    id: 'gif',
    words: ['gif', 'emoji', 'stiker', 'sticker', 'гиф'],
    skills: ['slack-gif-creator'],
    intent: 'animated GIF / emoji / sticker made frame by frame in Python (PIL)',
  },
  {
    id: 'art',
    words: ['art', 'sənət', 'sanat', 'generative', 'generativ', 'p5', 'p5js', 'pattern', 'naxış',
      'desen', 'particle', 'flowfield', 'poster', 'afişa', 'afis', 'afiş', 'арт'],
    skills: ['algorithmic-art'],
    intent: 'generative / algorithmic art with p5.js, interactive seed explorer',
  },
  {
    id: 'theme',
    words: ['tema', 'theme', 'rəng', 'reng', 'renk', 'color', 'colour', 'palitra', 'palette', 'palet',
      'font', 'şrift', 'srift', 'brand', 'brend', 'тема', 'цвет'],
    skills: ['theme-factory'],
    intent: 'choose or generate a color + font theme and apply it to a page, deck or artifact',
  },
  {
    id: 'logo',
    words: ['logo', 'loqo', 'ikon', 'icon', 'ikona', 'simvol', 'лого'],
    skills: ['frontend-design', 'algorithmic-art (for generative marks)'],
    intent: 'logo / icon: design an SVG mark; if animated, hand off to the motion route',
  },
  {
    id: 'slides',
    words: ['slayd', 'slide', 'slides', 'sunum', 'təqdimat', 'teqdimat', 'deck', 'prezentasiya',
      'presentation', 'pptx', 'слайд', 'презентация'],
    skills: ['anthropic-skills:pptx (if available)', 'theme-factory'],
    intent: 'presentation / slide deck',
  },
];

function normalize(s) {
  return s.toLocaleLowerCase('tr').replace(/[^\p{L}\p{N}\s]/gu, ' ').trim();
}

function main(raw) {
  let prompt = '';
  try {
    prompt = JSON.parse(raw).prompt || '';
  } catch {
    return;
  }
  if (prompt.trim().startsWith('/')) return; // explicit slash command already
  const words = normalize(prompt).split(/\s+/).filter(Boolean);
  if (words.length === 0 || words.length > MAX_WORDS) return;

  const hits = ROUTES.filter((r) => words.some((w) => r.words.includes(w)));
  if (hits.length === 0) return;

  const lines = [
    `Short creative request detected: "${prompt.trim()}".`,
    'Interpret it as follows and act on it (reply in the user\'s language, Azerbaijani if they wrote in it):',
  ];
  for (const r of hits) {
    lines.push(`- ${r.id}: ${r.intent}. Load skill(s): ${r.skills.join(', ')}.`);
  }
  lines.push(
    'Quality bar: follow .claude/CREATIVE_STANDARD.md - research every input fully, measure instead of guessing, ' +
      'verify the result frame by frame / at real sizes, and fix problems before handing over.',
  );
  lines.push(
    'Load the first matching skill with the Skill tool before doing anything else. ' +
      'If the request is missing one essential input (the source file, the text, the size), ' +
      'ask exactly one short question; otherwise pick sensible defaults, state them in one line, and start.',
  );

  process.stdout.write(
    JSON.stringify({
      hookSpecificOutput: { hookEventName: 'UserPromptSubmit', additionalContext: lines.join('\n') },
    }),
  );
}

let input = '';
process.stdin.on('data', (c) => (input += c));
process.stdin.on('end', () => main(input));
