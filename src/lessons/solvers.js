// Step-by-step solvers for every technique taught in the lessons.
//
// Each solver returns a problem:
//   { tokens, answer, kind, steps }
//   tokens – the problem as pieces; pieces with an `id` can be highlighted
//   kind   – 'number' | 'day' | 'digits' (how the answer is typed)
//   steps  – [{ say, expr?, value?, kind?, hl?, hold? }]
//     say   – what to think, in plain words
//     expr  – the small calculation for this step (shown as "expr = value")
//     value – the step's result; steps with a value become prompts in "Try it"
//     kind  – how this step's value is typed, if different from the problem's
//     hl    – token ids to highlight while on this step
//     hold  – what you're holding in your head after this step
// The last step's value is always the answer.

export const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
  'August', 'September', 'October', 'November', 'December']

const rnd = (min, max) => Math.floor(Math.random() * (max - min + 1)) + min
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)]
function rndNoZeroEnd(min, max) {
  let n
  do { n = rnd(min, max) } while (n % 10 === 0)
  return n
}

export const fmt = (n) => (typeof n === 'number' ? n.toLocaleString('en-US') : String(n))

/** Digits of n as tokens with ids like a2 (hundreds), a1 (tens), a0 (ones). */
function num(n, prefix) {
  const s = String(n)
  return [...s].map((t, i) => ({ id: `${prefix}${s.length - 1 - i}`, t }))
}
const sym = (t) => ({ t, sym: true })
const digitsOf = (n) => [...String(n)].map(Number)

function problem(tokens, answer, steps, kind = 'number') {
  // Every step says how its value is typed: numbers unless a step says otherwise,
  // and the last step (the answer) the same way as the whole problem.
  steps.forEach((s, i) => {
    if (s.value === undefined) return
    s.kind = i === steps.length - 1 ? kind : (s.kind || 'number')
  })
  return { tokens, answer, steps, kind }
}

// ---------------------------------------------------------------- addition

function addition(a = rndNoZeroEnd(101, 999), b = rndNoZeroEnd(101, 999)) {
  const [h, t, o] = digitsOf(b)
  const steps = [{ say: `Keep ${fmt(a)} in your head as one number.`, hl: ['a2', 'a1', 'a0'], hold: fmt(a) }]
  let run = a
  const parts = [[h * 100, 'b2', 'hundreds'], [t * 10, 'b1', 'tens'], [o, 'b0', 'ones']]
  for (const [part, id, name] of parts) {
    if (!part) {
      steps.push({ say: `${fmt(b)} has no ${name}, so there's nothing to add here.`, hl: [id], hold: fmt(run) })
      continue
    }
    const next = run + part
    steps.push({
      say: `Add the ${name} of ${fmt(b)}: that's ${fmt(part)}.`,
      expr: `${fmt(run)} + ${fmt(part)}`,
      value: next,
      hl: [id],
      hold: fmt(next),
    })
    run = next
  }
  return problem([...num(a, 'a'), sym(' + '), ...num(b, 'b')], a + b, finish(steps, a + b))
}

// ------------------------------------------------------------- complements

function complement100(n = rndNoZeroEnd(11, 99)) {
  const [t, o] = digitsOf(n)
  const steps = [
    { say: `Tens: what goes with ${t} to make 9?`, expr: `9 − ${t}`, value: 9 - t, hl: ['b1'] },
    { say: `Ones: what goes with ${o} to make 10?`, expr: `10 − ${o}`, value: 10 - o, hl: ['b0'] },
    { say: `Put the two digits together: ${9 - t} then ${10 - o}.`, value: 100 - n, hold: fmt(100 - n) },
  ]
  return problem([{ t: '100' }, sym(' − '), ...num(n, 'b')], 100 - n, steps)
}

function addNear(a = rnd(23, 89), b = rnd(1, 8) * 10 + pick([7, 8, 9])) {
  const r = Math.ceil(b / 10) * 10
  const d = r - b
  const steps = [
    { say: `${b} is close to ${r}. How far away is it?`, expr: `${r} − ${b}`, value: d, hl: ['b1', 'b0'] },
    { say: `Add the round number instead. It's much easier.`, expr: `${fmt(a)} + ${r}`, value: a + r, hold: fmt(a + r) },
    { say: `You added ${d} too many, so take ${d} away.`, expr: `${fmt(a + r)} − ${d}`, value: a + b, hold: fmt(a + b) },
  ]
  return problem([...num(a, 'a'), sym(' + '), ...num(b, 'b')], a + b, steps)
}

function subNear(a, b) {
  if (b === undefined) b = rnd(1, 7) * 10 + pick([7, 8, 9])
  const r = Math.ceil(b / 10) * 10
  if (a === undefined) a = rnd(r + 2, 99)
  const d = r - b
  const steps = [
    { say: `${b} is close to ${r}. How far away is it?`, expr: `${r} − ${b}`, value: d, hl: ['b1', 'b0'] },
    { say: `Take away the round number instead.`, expr: `${fmt(a)} − ${r}`, value: a - r, hold: fmt(a - r) },
    { say: `You took away ${d} too many, so give ${d} back.`, expr: `${fmt(a - r)} + ${d}`, value: a - b, hold: fmt(a - b) },
  ]
  return problem([...num(a, 'a'), sym(' − '), ...num(b, 'b')], a - b, steps)
}

function complementMix() {
  return pick([complement100, addNear, subNear])()
}

// ---------------------------------------------------------- multiplication

function times2x1(a = rndNoZeroEnd(12, 99), b = rnd(3, 9)) {
  const [t, o] = digitsOf(a)
  const p1 = t * 10 * b
  const p2 = o * b
  const steps = [
    { say: `Biggest part first: the tens. ${a} is ${t * 10} + ${o}.`, expr: `${t * 10} × ${b}`, value: p1, hl: ['a1', 'b0'], hold: fmt(p1) },
    { say: `Now the ones.`, expr: `${o} × ${b}`, value: p2, hl: ['a0', 'b0'], hold: `${fmt(p1)}, and ${p2}` },
    { say: `Add the two parts.`, expr: `${fmt(p1)} + ${p2}`, value: a * b, hold: fmt(a * b) },
  ]
  return problem([...num(a, 'a'), sym(' × '), ...num(b, 'b')], a * b, steps)
}

function times3x1(a = rndNoZeroEnd(101, 999), b = rnd(3, 9)) {
  const [h, t, o] = digitsOf(a)
  const p1 = h * 100 * b
  const steps = [
    { say: `Start with the hundreds.`, expr: `${h * 100} × ${b}`, value: p1, hl: ['a2', 'b0'], hold: fmt(p1) },
  ]
  let run = p1
  if (t) {
    const p2 = t * 10 * b
    steps.push({ say: `Now the tens.`, expr: `${t * 10} × ${b}`, value: p2, hl: ['a1', 'b0'], hold: `${fmt(run)}, and ${fmt(p2)}` })
    steps.push({ say: `Add it on straight away, so you only hold one number.`, expr: `${fmt(run)} + ${fmt(p2)}`, value: run + p2, hold: fmt(run + p2) })
    run += p2
  } else {
    steps.push({ say: `There are no tens, so skip them.`, hl: ['a1'], hold: fmt(run) })
  }
  if (o) {
    const p3 = o * b
    steps.push({ say: `Now the ones.`, expr: `${o} × ${b}`, value: p3, hl: ['a0', 'b0'], hold: `${fmt(run)}, and ${p3}` })
    steps.push({ say: `Add it on for the answer.`, expr: `${fmt(run)} + ${p3}`, value: run + p3, hold: fmt(run + p3) })
  }
  return problem([...num(a, 'a'), sym(' × '), ...num(b, 'b')], a * b, finish(steps, a * b))
}

function crissCross(a = rndNoZeroEnd(12, 99), b = rndNoZeroEnd(12, 99)) {
  const [A, B] = digitsOf(a)
  const [C, D] = digitsOf(b)
  const first = A * C * 100
  const outer = A * 10 * D
  const inner = B * C * 10
  const mid = first + outer + inner
  const last = B * D
  const steps = [
    { say: `First: the two tens digits. They're really tens, so you get hundreds.`, expr: `${A * 10} × ${C * 10}`, value: first, hl: ['a1', 'b1'], hold: fmt(first) },
    { say: `Cross: the outside pair.`, expr: `${A * 10} × ${D}`, value: outer, hl: ['a1', 'b0'], hold: fmt(first) },
    { say: `Cross: the inside pair.`, expr: `${B} × ${C * 10}`, value: inner, hl: ['a0', 'b1'], hold: fmt(first) },
    { say: `Add both cross parts to what you're holding.`, expr: `${fmt(first)} + ${outer} + ${inner}`, value: mid, hold: fmt(mid) },
    { say: `Last: the two ones digits.`, expr: `${B} × ${D}`, value: last, hl: ['a0', 'b0'], hold: `${fmt(mid)}, and ${last}` },
    { say: `Add it on for the answer.`, expr: `${fmt(mid)} + ${last}`, value: a * b, hold: fmt(a * b) },
  ]
  return problem([...num(a, 'a'), sym(' × '), ...num(b, 'b')], a * b, steps)
}

/** The "addition method": split the second number into tens and ones. */
function addMethod(a = rndNoZeroEnd(12, 99), b = rndNoZeroEnd(11, 19)) {
  const [bt, bo] = digitsOf(b)
  const p1 = a * bt * 10
  const p2 = a * bo
  const firstSay = bt === 1
    ? `Split ${b} into 10 + ${bo}. First, ${a} × 10: just add a zero.`
    : `Split ${b} into ${bt * 10} + ${bo}. First, ${a} × ${bt * 10}: do ${a} × ${bt}, then add a zero.`
  const steps = [
    { say: firstSay, expr: `${a} × ${bt * 10}`, value: p1, hl: ['b1'], hold: fmt(p1) },
    { say: `Hold on to ${fmt(p1)} (say it quietly if that helps). Now the ones.`, expr: `${a} × ${bo}`, value: p2, hl: ['b0'], hold: `${fmt(p1)}, and ${fmt(p2)}` },
    { say: `Add the two parts.`, expr: `${fmt(p1)} + ${fmt(p2)}`, value: a * b, hold: fmt(a * b) },
  ]
  return problem([...num(a, 'a'), sym(' × '), ...num(b, 'b')], a * b, steps)
}

function times11(a = rndNoZeroEnd(12, 99)) {
  const [A, B] = digitsOf(a)
  const s = A + B
  const steps = [{ say: `Add the two digits together.`, expr: `${A} + ${B}`, value: s, hl: ['a1', 'a0'], hold: String(s) }]
  if (s < 10) {
    steps.push({ say: `Put ${s} in the middle: ${A}, then ${s}, then ${B}.`, value: a * 11, hold: fmt(a * 11) })
  } else {
    steps.push({ say: `${s} won't fit in the middle! Keep the ${s - 10} there and carry the 1 to the ${A}.`, expr: `${A} + 1`, value: A + 1, hl: ['a1'] })
    steps.push({ say: `Read it off: ${A + 1}, then ${s - 10}, then ${B}.`, value: a * 11, hold: fmt(a * 11) })
  }
  return problem([...num(a, 'a'), sym(' × '), { t: '11' }], a * 11, steps)
}

// ---------------------------------------------------------------- squaring

function square(a = rndNoZeroEnd(11, 99)) {
  const [t, o] = digitsOf(a)
  const tokens = [...num(a, 'a'), sym('²')]
  if (o === 5) {
    const p = t * (t + 1)
    return problem(tokens, a * a, [
      { say: `It ends in 5! Multiply the first digit, ${t}, by the next number up, ${t + 1}.`, expr: `${t} × ${t + 1}`, value: p, hl: ['a1'], hold: String(p) },
      { say: `Stick 25 on the end.`, value: a * a, hl: ['a0'], hold: fmt(a * a) },
    ])
  }
  const down = o < 5
  const d = down ? o : 10 - o
  const round = down ? a - d : a + d
  const other = down ? a + d : a - d
  const prod = round * other
  const steps = [
    {
      say: down ? `Go down to the nearest ten, ${round}. How far is that?` : `Go up to the nearest ten, ${round}. How far is that?`,
      expr: down ? `${a} − ${round}` : `${round} − ${a}`,
      value: d,
      hl: ['a0'],
    },
    { say: `Now go the same distance the other way.`, expr: down ? `${a} + ${d}` : `${a} − ${d}`, value: other },
    {
      say: `Multiply the two numbers. ${round} is round, so do ${round / 10} × ${other} and add a zero.`,
      expr: `${round} × ${other}`,
      value: prod,
      hold: fmt(prod),
    },
    { say: `Square the distance.`, expr: `${d}²`, value: d * d, hold: `${fmt(prod)}, and ${d * d}` },
    { say: `Add it on for the answer.`, expr: `${fmt(prod)} + ${d * d}`, value: a * a, hold: fmt(a * a) },
  ]
  return problem(tokens, a * a, steps)
}

function square5(t = rnd(1, 9)) {
  return square(t * 10 + 5)
}

// ------------------------------------------------------------ day of week

// Doomsday dates: in any year these all fall on the same weekday.
const DOOM_DATE = { 1: [3, 4], 2: [28, 29], 3: 14, 4: 4, 5: 9, 6: 6, 7: 11, 8: 8, 9: 5, 10: 10, 11: 7, 12: 12 }
export const DOOM_HINT = {
  1: 'January 3 (January 4 in a leap year)',
  2: 'February 28 (29 in a leap year)',
  3: 'March 14, "Pi Day" (3/14)',
  4: 'April 4 (4/4)',
  5: 'May 9 ("working 9 to 5")',
  6: 'June 6 (6/6)',
  7: 'July 11 (7/11, like the 7-Eleven)',
  8: 'August 8 (8/8)',
  9: 'September 5 ("working 9 to 5")',
  10: 'October 10 (10/10)',
  11: 'November 7 (11/7, 7-Eleven again)',
  12: 'December 12 (12/12)',
}

const isLeap = (y) => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0
const daysIn = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate()

function dayOfWeek(y = rnd(1950, 2050), m = rnd(1, 12), d) {
  if (d === undefined) d = rnd(1, daysIn(y, m))
  const centuryDay = y < 2000 ? 3 : 2 // 1900s: Wednesday, 2000s: Tuesday
  const yy = y % 100
  const q = Math.floor(yy / 4)
  const s = yy + q
  const r = s % 7
  const doom = (centuryDay + r) % 7
  const leap = isLeap(y)
  const anchor = m <= 2 ? DOOM_DATE[m][leap ? 1 : 0] : DOOM_DATE[m]
  const diff = d - anchor
  const shift = ((diff % 7) + 7) % 7
  const answer = DAYS[(doom + shift) % 7]
  const month = MONTHS[m - 1]

  const steps = [
    {
      say: `${y < 2000 ? 'The 1900s' : 'The 2000s'} start from a fixed day (1900s: Wednesday, 2000s: Tuesday).`,
      value: DAYS[centuryDay], kind: 'day', hl: ['y3', 'y2'],
    },
    { say: `Take the last two digits, ${yy}. How many 4s fit into it? Ignore any remainder.`, expr: `${yy} ÷ 4`, value: q, hl: ['y1', 'y0'] },
    { say: `Add that to the two digits.`, expr: `${yy} + ${q}`, value: s },
    { say: `Take out as many 7s (whole weeks) as you can. What's left over?`, expr: `${s} ÷ 7, leftover`, value: r },
    {
      say: `Count that many days on from ${DAYS[centuryDay]}. That's ${y}'s doomsday.`,
      expr: `${DAYS[centuryDay]} + ${r}`, value: DAYS[doom], kind: 'day', hold: `Doomsday ${y}: ${DAYS[doom]}`,
    },
    {
      say: `Which ${month} date is a doomsday? It's ${DOOM_HINT[m]}${m <= 2 ? (leap ? `, and ${y} is a leap year` : `, and ${y} isn't a leap year`) : ''}.`,
      expr: `Doomsday date in ${month}`, value: anchor, hl: ['m'], hold: `${month} ${anchor} is a ${DAYS[doom]}`,
    },
    {
      say: diff >= 0
        ? `${month} ${d} is ${diff} days after ${month} ${anchor}. Take out whole weeks (7s).`
        : `${month} ${d} is ${-diff} days before ${month} ${anchor}. Take out whole weeks, then turn going back into going forward: back 1 is forward 6, back 2 is forward 5, and so on.`,
      expr: `Days to count forward (0–6)`, value: shift, hl: ['d'],
    },
    {
      say: `Count ${shift} day${shift === 1 ? '' : 's'} on from ${DAYS[doom]}.`,
      expr: `${DAYS[doom]} + ${shift}`, value: answer, kind: 'day', hold: answer,
    },
  ]
  const tokens = [{ id: 'm', t: month }, { t: ' ' }, { id: 'd', t: String(d) }, { t: ', ' }, ...num(y, 'y')]
  return problem(tokens, answer, steps, 'day')
}

// ---------------------------------------------------------- phonetic code

export const SOUND_TABLE = [
  { digit: 0, sounds: 'S, Z', hook: 'Zero starts with a z sound.' },
  { digit: 1, sounds: 'T, D', hook: 'T and d have one downstroke.' },
  { digit: 2, sounds: 'N', hook: 'n has two downstrokes.' },
  { digit: 3, sounds: 'M', hook: 'm has three downstrokes.' },
  { digit: 4, sounds: 'R', hook: 'fouR ends in r.' },
  { digit: 5, sounds: 'L', hook: 'Hold up 5 fingers: thumb and finger make an L.' },
  { digit: 6, sounds: 'J, SH, CH', hook: 'A J looks like a backwards 6.' },
  { digit: 7, sounds: 'K, G', hook: 'A K can be drawn with two 7s.' },
  { digit: 8, sounds: 'F, V', hook: 'A handwritten f has two loops, like 8.' },
  { digit: 9, sounds: 'P, B', hook: 'P is a 9 flipped around.' },
]

// Words split into sounds. "M3" is a sound worth 3; pieces without a digit are free.
const WORDS = [
  'M3 oo N2', 'C7 a T1', 'F8 i SH6', 'D1 o G7', 'R4 o PE9', 'N2 ai L5', 'T1 u B9', 'M3 a P9',
  'C7 a KE7', 'L5 io N2', 'P9 e N2', 'B9 e LL5', 'T1 R4 ee', 'R4 ai N2', 'SH6 e LL5', 'J6 a R4',
  'G7 oa T1', 'N2 o TE1', 'M3 u G7', 'L5 ea F8', 'R4 o CK7', 'F8 a N2', 'B9 u S0', 'K7 i TE1',
  'M3 ou SE0', 'L5 a M3 P9', 'N2 o SE0', 'W i N2 D1 ow', 'T1 oa S0 T1', 'B9 oo K7', 'V8 a N2',
  'CH6 ee SE0', 'G7 a M3 E', 'R4 oa D1', 'S0 o CK7', 'F8 o R4 K7',
]

function parseWord(spec) {
  return spec.split(' ').map((piece) => {
    const m = piece.match(/^([A-Za-z]+)(\d)?$/)
    return { t: m[1].toLowerCase(), digit: m[2] === undefined ? null : Number(m[2]) }
  })
}

function phoneticWord(spec = pick(WORDS)) {
  const pieces = parseWord(spec)
  const tokens = pieces.map((p, i) => ({ id: `p${i}`, t: p.t }))
  const answer = pieces.filter((p) => p.digit !== null).map((p) => p.digit).join('')
  const free = pieces.filter((p) => p.digit === null).map((p) => p.t)
  const steps = []
  if (free.length) {
    steps.push({ say: `Vowels and w, h, y are free: ${free.map((f) => `"${f}"`).join(', ')} ${free.length === 1 ? "doesn't" : "don't"} count.`, hl: pieces.flatMap((p, i) => (p.digit === null ? [`p${i}`] : [])) })
  }
  pieces.forEach((p, i) => {
    if (p.digit === null) return
    const row = SOUND_TABLE[p.digit]
    steps.push({
      say: `The "${p.t}" sound. Which digit is it?`,
      expr: `"${p.t}" sound`,
      value: p.digit,
      kind: 'digits',
      hl: [`p${i}`],
      hint: row.hook,
    })
  })
  steps.push({ say: `Read the digits in order.`, value: answer, kind: 'digits', hold: answer })
  return problem(tokens, answer, steps, 'digits')
}

function phoneticSound(digit = rnd(0, 9)) {
  const row = SOUND_TABLE[digit]
  const sound = pick(row.sounds.split(', '))
  return problem(
    [{ t: `The "${sound}" sound`, id: 's' }],
    String(digit),
    [{ say: row.hook, value: String(digit), kind: 'digits', hl: ['s'] }],
    'digits',
  )
}

function phoneticMix() {
  return Math.random() < 0.4 ? phoneticSound() : phoneticWord()
}

// ---------------------------------------------------------------- helpers

/** Make sure the last step carries the answer. */
function finish(steps, answer) {
  const last = steps[steps.length - 1]
  if (last.value !== answer) steps.push({ say: `So the answer is ${fmt(answer)}.`, value: answer, hold: fmt(answer) })
  return steps
}

export const SOLVERS = {
  addition,
  complement100,
  addNear,
  subNear,
  complementMix,
  times2x1,
  times3x1,
  crissCross,
  addMethod,
  times11,
  square,
  square5,
  dayOfWeek,
  phoneticWord,
  phoneticSound,
  phoneticMix,
}

/** Build a problem. `args` gives a fixed example; leave it out for a random one. */
export function makeProblem(solver, args = []) {
  const fn = SOLVERS[solver]
  if (!fn) throw new Error(`Unknown solver: ${solver}`)
  return fn(...args)
}

/** The problem's text, e.g. "47 × 8". */
export function problemText(p) {
  return p.tokens.map((t) => t.t).join('')
}

const normDay = (s) => s.toLowerCase().replace(/[^a-z]/g, '')

/** Is `given` (what the learner typed or picked) the same as `expected`? */
export function isCorrect(kind, given, expected) {
  const g = String(given ?? '').trim()
  if (!g) return false
  if (kind === 'day') {
    const want = normDay(String(expected))
    const got = normDay(g)
    return got.length >= 3 && want.startsWith(got)
  }
  if (kind === 'digits') return g.replace(/\D/g, '') === String(expected).replace(/\D/g, '')
  const n = Number(g.replace(/[,\s]/g, '').replace('−', '-'))
  return Number.isFinite(n) && n === Number(expected)
}
