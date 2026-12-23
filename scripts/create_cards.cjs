// Optional local build. The profile and dashboard workflow use the committed SVG files.
const icons = require('simple-icons')
const { mkdirSync, writeFileSync } = require('node:fs')
const { join } = require('node:path')
const assets = join(__dirname, '..', 'assets')
mkdirSync(join(assets, 'skills'), { recursive: true })

const escape = s => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;')
const skills = [
  ['languages', 'Languages', '#52efff', [
    ['Javascript'], ['Typescript', '60aaff'], ['Python', 'ffda63'], ['Html5', 'ff744f'], ['Css', 'c594ff']]],
  ['frontend', 'Frontend', '#ff9d82', [
    ['React'], ['Tailwindcss', '38d5ef', 'Tailwind'], ['Vite', 'b799ff'], ['Reactrouter', 'ff747b', 'Router'], ['Radixui', 'eee9ff']]],
  ['backend', 'Backend & APIs', '#c69bff', [
    ['Nodedotjs', '8bda6b'], ['Express', 'ffffff'], ['Fastapi', '39e4be'], ['Flask', '93ddff'], ['Modelcontextprotocol', 'ffc3ec', 'MCP']]],
  ['data', 'Databases & storage', '#5af0c2', [
    ['Mongodb', '6ada78'], ['Postgresql', '89beff', 'Postgres'], ['Redis', 'ff6269'], ['Supabase'], ['Mongoose', 'ff8e9f']]],
  ['analysis', 'Data analysis & maps', '#ff98cd', [
    ['Opencv', 'b497ff'], ['Numpy', '67d4ff'], ['Pandas', 'ffadce'], ['Leaflet', '90e578'], ['Googlemaps', '72adff', 'Maps']]],
  ['delivery', 'Testing & deployment', '#ffcf78', [
    ['Git', 'ff795c'], ['Jest', 'ff91a8'], ['Docker', '56bfff'], ['Githubactions', '82aaff', 'Actions'], ['Vercel', 'ffffff']]],
]

function save(file, title, description, color, height, body) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -4 480 ${height + 8}" width="480" height="${height + 8}" role="img" aria-labelledby="title desc">
<title id="title">${escape(title)}</title><desc id="desc">${escape(description)}</desc>
<defs>
  <radialGradient id="sky" cx="95%" cy="0%" r="80%">
    <stop stop-color="${color}" stop-opacity=".19"/><stop offset="1" stop-color="#201b52" stop-opacity="0"/>
  </radialGradient>
</defs>
<style>@media (prefers-reduced-motion: reduce) { .motion { display:none } }</style>
<rect width="480" height="${height}" rx="18" fill="#111132"/>
<rect x="1" y="1" width="478" height="${height-2}" rx="17" fill="url(#sky)" stroke="${color}" stroke-opacity=".42"/>
<g font-family="Arial, sans-serif" fill="#fffaf6">
${body.join('\n')}
</g></svg>\n`
  writeFileSync(join(assets, file + '.svg'), svg)
}

skills.forEach(([file, title, color, row], i) => {
  const body = [
    `<path fill="${color}" d="M20 23h5v-5h5v5h5v5h-5v5h-5v-5h-5z"/>`,
    `<text x="45" y="33" font-size="21" font-weight="700">${escape(title)}</text>`,
    `<text x="457" y="32" text-anchor="end" fill="${color}" font-family="monospace" font-size="16">0${i+1}</text>`,
    '<path stroke="#38345e" d="M20 47H460"/>',
  ]
  const names = row.map(([key, tint, label], index) => {
    const icon = icons['si' + key]
    const x = 56 + index * 92
    body.push(`<g transform="translate(${x} 62)"><title>${escape(icon.title)}</title>
<path transform="translate(-18 0) scale(1.5)" fill="#${tint || icon.hex}" d="${icon.path}"/>
<text y="61" text-anchor="middle" font-size="15" fill="#e4e3fa">${escape(label || icon.title)}</text></g>`)
    return icon.title
  })
  save('skills/' + file, title, names.join(', '), color, 142, body)
})

// Each row of a sprite is a 4px strip. Color, highlight and shade share a palette.
const projects = [
  ['medpath', 'MedPath', 'Independent project', '#54e8ff',
    ['Students compare medical colleges and check', 'past NEET cutoffs to narrow their choices.'],
    'TypeScript   /   MongoDB   /   Redis', [
      '.....aaaaaa.....','....ahhhhhaa....','....ah....sa....','..aaaaaaaaaaaa..',
      '.ahhhhhhhhhhhha.','.ahaaaaaaaaaaas.','.ahaaaahhaaaaas.','.ahaaaahhaaaaas.',
      '.ahaahhhhhhaaas.','.ahaahhhhhhaaas.','.ahaaaahhaaaaas.','.ahaaaahhaaaaas.',
      '.ahaaaaaaaaaaas.','.aaaaaaaaaaaaas.','..ssssssssssss..']],
  ['nirmaan-iq', 'Nirmaan IQ', 'Smart India Hackathon', '#ffa383',
    ['A prototype that compares satellite images', 'and flags building changes for human review.'],
    'FastAPI   /   OpenCV   /   NumPy', [
      '.......aa.......','.....aahhaa.....','...aahhhhhhaa...','.aahhhhhhhhhhaa.',
      '.ssaahhhhhhaass.','...ssaahhaass...','..aa.ssaass.aa..','.ahhaa.ss.aahha.',
      '.ssaahhaahhaass.','...ssaahhaass...','..aa.ssaass.aa..','.ahhaa.ss.aahha.',
      '.ssaahhaahhaass.','...ssaahhaass...','.....ssaass.....','.......ss.......']],
  ['mock-tests', 'AI Mock Tests', 'Internship  /  Team project', '#cba0ff',
    ['Students take timed mock exams and review', 'their scores. OCR helps import questions.'],
    'React   /   Express   /   OCR', [
      '....aaaaaaaa....','...ahhhhhhhha...','..aassssssssaa..','..ahhhhhhhhhhs..',
      '..ahhhhhhhhhhs..','..ahhhhhhsshhs..','..ahhhhhsshhhs..','..ahhshsshhhhs..',
      '..ahhssshhhhhs..','..ahhhshhhhhhs..','..ahhhhhhhhhhs..','..ahhaaaaaahhs..',
      '..ahhhhhhhhhhs..','..ahhaaaahhhhs..','..ahhhhhhhhhhs..','..ssssssssssss..']],
  ['trilink', 'TRILINK', 'LT Supercom Hackathon', '#66f1c6',
    ['A hiring prototype that matches candidates', 'to jobs by skill and tracks applications.'],
    'React   /   TypeScript   /   TanStack', [
      '......aaaa......','.....ahhhha.....','.....ahhaas.....','.....aaaaas.....',
      '......ssss......','.......aa.......','......aaaa......','.....aa..aa.....',
      '....aa....aa....','...aa......aa...','..aaaa....aaaa..','.ahhhha..ahhhha.',
      '.ahhaasaaahhaas.','.aaaaas..aaaaas.','..ssss....ssss..']],
  ['universities', 'University Discovery', 'Internship  /  Team project', '#ff9ed1',
    ['Students explore campuses on a map and', 'compare universities side by side.'],
    'React   /   Node.js   /   Leaflet', [
      '......aaaa......','....aahhhhaa....','..aahhhhhhhhaa..','aahhhhhhhhhhhhaa',
      'ssssssssssssssss','................','..ah...ah...ah..','..as...as...as..',
      '..as...as...as..','..as...as...as..','..as...as...as..','..as...as...as..',
      '.aaaaaaaaaaaaaa.','.hhhhhhhhhhhhhh.','ssssssssssssssss']],
  ['swiggy-campus', 'Swiggy Campus', 'Independent hackathon concept', '#ffcf78',
    ['Students order food on campus while', 'vendors manage queues and pickup times.'],
    'AI assistance   /   MCP   /   Food ordering', [
      '....h...h...h...','...h...h...h....','....h...h...h...','................',
      '......aaaa......','......ahhs......','....aaaaaaaa....','...ahhaaaaaas...',
      '..ahhaaaaaaaas..','..ahaaaaaaaaas..','.ahaaaaaaaaaaas.','.aaaaaaaaaaaaas.',
      '.ssssssssssssss.','................','hhhhhhhhhhhhhhhh','.aaaaaaaaaaaaaa.']],
]

for (const [file, name, type, color, lines, stack, sprite] of projects) {
  const shades = { a: color, h: '#fff7ef', s: color }
  const body = [
    `<text x="24" y="35" font-size="13" letter-spacing="1" font-weight="bold" fill="${color}">${type.toUpperCase()}</text>`,
    `<text x="23" y="78" font-size="31" font-weight="bold" letter-spacing="-.7">${name}</text>`,
    '<g transform="translate(388 25)">',
    `<path class="motion" fill="${color}" d="M-15 13h4V9h3v4h4v3h-4v4h-3v-4h-4zM66 46h3v-3h3v3h3v3h-3v3h-3v-3h-3z">
<animate attributeName="opacity" values=".25;1;.25" dur="4s" repeatCount="indefinite"/></path>`,
  ]
  for (const [key, fill] of Object.entries(shades)) {
    const path = sprite.flatMap((row, y) => [...row].map((pixel, x) =>
      pixel === key ? `M${x*4} ${y*4}h4v4h-4z` : '')).join('')
    body.push(`<path fill="${fill}" opacity="${key === 's' ? .55 : 1}" d="${path}"/>`)
  }
  body.push('</g>')
  lines.forEach((line, i) => body.push(`<text x="24" y="${121 + i*25}" font-size="19" fill="#deddf6">${line}</text>`))
  body.push('<path stroke="#3b385f" d="M24 168H456"/>',
    `<text x="24" y="198" fill="${color}" font-weight="bold" font-size="16" xml:space="preserve">${stack}</text>`)
  if (file !== 'swiggy-campus') body.push(`<path d="M438 200l15-15m-13 0h13v13" fill="none" stroke="${color}" stroke-width="2.5"/>`)
  save(file, name, lines.join(' '), color, 220, body)
}
