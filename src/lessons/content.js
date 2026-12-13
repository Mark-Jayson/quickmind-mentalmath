// Lesson content. Each lesson is a list of blocks the learner steps through,
// followed by a mastery quiz built from `quiz` (a solver in solvers.js).
//
// Block types:
//   explain     { title, body (HTML), why? (HTML), tip? }
//   area        { title, a, b, body? }          tap-to-reveal area model
//   walkthrough { title, solver, args, body? }  worked example, one step at a time
//   check       { title, question, choices, answer, explain }
//   try         { title, solver, count, body? } guided practice
//
// Body HTML is written here by us (never user input), so it's safe to render.

import { SOUND_TABLE, DOOM_HINT, MONTHS } from './solvers'

const pairs = [[1, 9], [2, 8], [3, 7], [4, 6], [5, 5]]
  .map(([a, b]) => `<span class="pair"><b>${a}</b> + <b>${b}</b></span>`).join('')

const soundRows = SOUND_TABLE
  .map((r) => `<tr><td class="big">${r.digit}</td><td><b>${r.sounds}</b></td><td>${r.hook}</td></tr>`).join('')

const doomRows = Object.entries(DOOM_HINT)
  .map(([m, hint]) => `<tr><td><b>${MONTHS[m - 1]}</b></td><td>${hint.replace(/^\w+ /, '')}</td></tr>`).join('')

export const LESSONS = [
  {
    id: 'left_to_right_addition',
    title: 'Left-to-Right Addition',
    tagline: 'Add the big parts first, the way mental math experts do.',
    level: 'Beginner',
    minutes: 6,
    quiz: 'addition',
    blocks: [
      {
        type: 'explain',
        title: 'Why go left to right?',
        body: `<p>At school you add on paper from <strong>right to left</strong>: ones, then tens, then hundreds.</p>
<p>In your head it's easier the other way round. Start with the <strong>biggest part</strong>. You'll know roughly what the answer is straight away, and you only ever hold <strong>one number</strong> in your head.</p>`,
        why: `<p>On paper, right to left means you never have to rub out a digit when you carry. In your head there's nothing to rub out, so you can start with the part that matters most.</p>`,
      },
      {
        type: 'explain',
        title: 'Keep one number, add the other in pieces',
        body: `<p>Keep the first number whole. Then add the second number one piece at a time: <strong>hundreds</strong>, then <strong>tens</strong>, then <strong>ones</strong>.</p>
<div class="worked"><p><b>672 + 495</b></p><p>672 + 400 = <b>1,072</b></p><p>1,072 + 90 = <b>1,162</b></p><p>1,162 + 5 = <b>1,167</b></p></div>`,
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'addition', args: [672, 495], body: 'Press <b>Next step</b>. Watch the highlighted digits and the bubble showing what\'s in your head.' },
      {
        type: 'check',
        title: 'Quick check',
        question: 'To work out 538 + 241 left to right, what do you do first?',
        choices: ['8 + 1', '538 + 200', '500 + 200 + 40'],
        answer: 1,
        explain: 'Keep 538 whole and add the hundreds of 241: 538 + 200 = 738. Then add 40, then 1.',
      },
      {
        type: 'explain',
        title: 'Carries take care of themselves',
        body: `<p>Sometimes a step goes over a hundred or a thousand, like <b>1,072 + 90 = 1,162</b>. That's fine: you just say the new number. There's no separate "carry" to remember.</p>`,
        tip: 'Say the running total quietly to yourself after each step. Hearing it makes it easier to hold.',
      },
      { type: 'walkthrough', title: 'One with bigger carries', solver: 'addition', args: [867, 586] },
      { type: 'try', title: 'Your turn', solver: 'addition', count: 3, body: 'The first one is guided. After that, try the whole thing in your head.' },
    ],
  },

  {
    id: 'complement_addition',
    title: 'Complements: Make It Round',
    tagline: 'Use "friends of 10 and 100" to add and subtract without carrying.',
    level: 'Beginner',
    minutes: 8,
    quiz: 'complementMix',
    blocks: [
      {
        type: 'explain',
        title: 'Friends of 10',
        body: `<p>Two numbers that add up to 10 are <strong>complements</strong>. There are only five pairs to know:</p>
<div class="pairs">${pairs}</div>
<p>Learn these until you don't have to think about them. They're the secret behind this whole lesson.</p>`,
      },
      {
        type: 'check',
        title: 'Quick check',
        question: 'What goes with 7 to make 10?',
        choices: ['3', '4', '7'],
        answer: 0,
        explain: '7 + 3 = 10, so 3 is the complement of 7.',
      },
      {
        type: 'explain',
        title: 'Friends of 100',
        body: `<p>To find what goes with a two-digit number to make 100:</p>
<ul><li>the <strong>tens</strong> digits add up to <strong>9</strong></li><li>the <strong>ones</strong> digits add up to <strong>10</strong></li></ul>
<div class="worked"><p><b>100 − 37</b></p><p>3 goes with <b>6</b> to make 9.</p><p>7 goes with <b>3</b> to make 10.</p><p>So the answer is <b>63</b>.</p></div>`,
        why: `<p>Check it: 37 + 63. The ones make 7 + 3 = 10, which carries 1 into the tens. Then 3 + 6 + 1 = 10 tens, which is 100. That carried 1 is why the tens only need to make 9.</p>`,
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'complement100', args: [37] },
      {
        type: 'explain',
        title: 'Add by rounding up',
        body: `<p><b>67 + 28</b> has a messy carry. But 28 is only <strong>2 less than 30</strong>, and adding 30 is easy:</p>
<div class="worked"><p>67 + 30 = <b>97</b></p><p>You added 2 too many, so 97 − 2 = <b>95</b>.</p></div>
<p>This works best when the number ends in <strong>7, 8 or 9</strong>.</p>`,
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'addNear', args: [67, 28] },
      {
        type: 'explain',
        title: 'Subtract by overshooting',
        body: `<p>The same trick works backwards. For <b>83 − 28</b>, take away 30 instead:</p>
<div class="worked"><p>83 − 30 = <b>53</b></p><p>You took away 2 too many, so give them back: 53 + 2 = <b>55</b>.</p></div>`,
        tip: 'No borrowing, no crossing out. Round, then fix.',
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'subNear', args: [83, 28] },
      { type: 'try', title: 'Your turn', solver: 'complementMix', count: 3, body: "You'll get a mix of all three tricks." },
    ],
  },

  {
    id: '2by1_multiplication',
    title: '2-Digit × 1-Digit',
    tagline: 'Split the number, multiply the big part first, then add.',
    level: 'Beginner',
    minutes: 6,
    quiz: 'times2x1',
    blocks: [
      {
        type: 'explain',
        title: 'Split it up',
        body: `<p><b>47 × 8</b> looks hard. But 47 is just <strong>40 + 7</strong>. So you can multiply each part by 8 and add the results.</p>
<p>The picture below shows why that works: 47 × 8 is a rectangle, and splitting 47 splits it into two smaller rectangles.</p>`,
      },
      { type: 'area', title: 'See it as a picture', a: 47, b: 8 },
      {
        type: 'explain',
        title: 'Biggest part first',
        body: `<p>Always start with the <strong>tens</strong>. You get the big part of the answer straight away, and the small part is easy to add on.</p>
<div class="worked"><p><b>47 × 8</b></p><p>40 × 8 = <b>320</b></p><p>7 × 8 = <b>56</b></p><p>320 + 56 = <b>376</b></p></div>`,
        tip: 'Times tables are the engine of mental math. If 7 × 8 makes you pause, it\'s worth practising your tables up to 9 × 9.',
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'times2x1', args: [47, 8] },
      {
        type: 'check',
        title: 'Quick check',
        question: 'For 63 × 7, what do you multiply first?',
        choices: ['3 × 7', '60 × 7', '63 × 70'],
        answer: 1,
        explain: 'Biggest part first: 60 × 7 = 420. Then 3 × 7 = 21, and 420 + 21 = 441.',
      },
      { type: 'try', title: 'Your turn', solver: 'times2x1', count: 3 },
    ],
  },

  {
    id: '3by1_multiplication',
    title: '3-Digit × 1-Digit',
    tagline: 'The same idea with one more part. Add as you go.',
    level: 'Intermediate',
    minutes: 7,
    quiz: 'times3x1',
    blocks: [
      {
        type: 'explain',
        title: 'One more part',
        body: `<p>A three-digit number splits into <strong>hundreds, tens and ones</strong>. <b>632</b> is 600 + 30 + 2.</p>
<p>Multiply each part, starting with the biggest, and add each result on as soon as you have it.</p>`,
      },
      { type: 'area', title: 'See it as a picture', a: 632, b: 7 },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'times3x1', args: [632, 7] },
      {
        type: 'explain',
        title: 'Add as soon as you can',
        body: `<p>Don't try to hold three answers at once (4,200 and 210 and 14). Combine them straight away, so you only ever hold <strong>one running total</strong>:</p>
<div class="worked"><p>4,200 → <b>4,410</b> → <b>4,424</b></p></div>`,
        tip: 'For the hundreds, do the small multiplication and add two zeros: 6 × 7 = 42, so 600 × 7 = 4,200.',
      },
      {
        type: 'check',
        title: 'Quick check',
        question: 'In 508 × 6, the tens digit is 0. What do you do with it?',
        choices: ["Skip it: there's nothing to add", 'Multiply 0 × 6 = 6', 'Start again with 58 × 6'],
        answer: 0,
        explain: '0 tens times anything is 0, so skip straight to the ones: 3,000 + 48 = 3,048.',
      },
      { type: 'walkthrough', title: 'One with a zero in the middle', solver: 'times3x1', args: [508, 6] },
      { type: 'try', title: 'Your turn', solver: 'times3x1', count: 3 },
    ],
  },

  {
    id: 'squaring_numbers',
    title: 'Squaring Numbers',
    tagline: 'Two tricks that make squaring any two-digit number quick.',
    level: 'Intermediate',
    minutes: 10,
    quiz: 'square',
    blocks: [
      {
        type: 'explain',
        title: 'What is a square?',
        body: `<p>Squaring a number means multiplying it by itself. <b>7²</b> means 7 × 7 = 49, and <b>23²</b> means 23 × 23.</p>
<p>Squares are one of the most impressive things to do in your head, and there are two neat tricks for them.</p>`,
      },
      {
        type: 'explain',
        title: 'Trick 1: numbers ending in 5',
        body: `<p>For a number ending in 5:</p>
<ol><li>Take the first digit and multiply it by the <strong>next number up</strong>.</li><li>Stick <strong>25</strong> on the end.</li></ol>
<div class="worked"><p><b>35²</b>: 3 × 4 = 12, then 25 → <b>1,225</b></p><p><b>65²</b>: 6 × 7 = 42, then 25 → <b>4,225</b></p></div>`,
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'square', args: [35] },
      { type: 'try', title: 'Try the 5 trick', solver: 'square5', count: 2 },
      {
        type: 'explain',
        title: 'Trick 2: up and down',
        body: `<p>For any other number, go <strong>up and down by the same amount</strong> so one of the numbers is round. Multiply those two, then add the <strong>distance squared</strong>.</p>
<div class="worked"><p><b>47²</b>: 47 is 3 away from 50.</p><p>Up 3 → <b>50</b>, down 3 → <b>44</b></p><p>50 × 44 = <b>2,200</b></p><p>Add 3² = 9 → <b>2,209</b></p></div>
<p>Ends in 1 to 4? Go <strong>down</strong> to the round number. Ends in 6 to 9? Go <strong>up</strong>.</p>`,
        why: `<p>(a + d) × (a − d) = a² − d². That's a bit less than a², and the gap is exactly d². So adding d² back gets you a². For 47: 50 × 44 = 2,209 − 9.</p>`,
      },
      {
        type: 'check',
        title: 'Quick check',
        question: 'To square 62, which round number should you use?',
        choices: ['60', '70', '100'],
        answer: 0,
        explain: '62 is just 2 above 60. So do 60 × 64 = 3,840, then add 2² = 4 to get 3,844.',
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'square', args: [87] },
      { type: 'try', title: 'Your turn', solver: 'square', count: 3 },
    ],
  },

  {
    id: '2by2_criss_cross',
    title: '2-Digit × 2-Digit (Criss-Cross)',
    tagline: 'Four small multiplications, combined left to right.',
    level: 'Advanced',
    minutes: 10,
    quiz: 'crissCross',
    blocks: [
      {
        type: 'explain',
        title: 'Four little multiplications',
        body: `<p>When both numbers have two digits, split <em>both</em> of them. <b>46 × 73</b> is (40 + 6) × (70 + 3), which makes <strong>four parts</strong>.</p>
<p>Tap the boxes to see the four parts. Add them up and you get the answer.</p>`,
      },
      { type: 'area', title: 'See it as a picture', a: 46, b: 73 },
      {
        type: 'explain',
        title: 'First, cross, last',
        body: `<ol><li><strong>First:</strong> tens × tens. 40 × 70 = <b>2,800</b>. Hold it.</li>
<li><strong>Cross:</strong> the outside pair (40 × 3 = 120) and the inside pair (6 × 70 = 420). Add both on: <b>3,340</b>.</li>
<li><strong>Last:</strong> ones × ones. 6 × 3 = 18. Add it on: <b>3,358</b>.</li></ol>`,
        tip: 'Before you start, estimate: 46 × 73 is about 50 × 70 = 3,500. If your answer is nowhere near, something slipped.',
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'crissCross', args: [46, 73] },
      {
        type: 'check',
        title: 'Quick check',
        question: 'In 52 × 34, which two products make the "cross"?',
        choices: ['50 × 30 and 2 × 4', '50 × 4 and 2 × 30', '52 × 3 and 52 × 4'],
        answer: 1,
        explain: 'The cross pairs a tens digit with the other number\'s ones digit: 50 × 4 = 200 and 2 × 30 = 60.',
      },
      { type: 'try', title: 'Your turn', solver: 'crissCross', count: 2, body: "These are big. Take your time, and use the guide whenever you need it." },
    ],
  },

  {
    id: 'phonetic_code',
    title: 'The Phonetic Code',
    tagline: 'Turn numbers into words, because words are easier to remember.',
    level: 'Intermediate',
    minutes: 10,
    quiz: 'phoneticMix',
    blocks: [
      {
        type: 'explain',
        title: 'Numbers are hard to remember. Words are easy.',
        body: `<p>Try remembering <b>3,295</b>. Now try remembering "<b>moon ball</b>". They're the same thing! The phonetic code (also called the major system) lets you turn one into the other.</p>
<p>Each digit is a <strong>consonant sound</strong>. Each one has a little memory hook:</p>
<table class="codes"><thead><tr><th>Digit</th><th>Sounds</th><th>Memory hook</th></tr></thead><tbody>${soundRows}</tbody></table>`,
      },
      {
        type: 'check',
        title: 'Quick check',
        question: 'Which digit is the M sound?',
        choices: ['3', '5', '8'],
        answer: 0,
        explain: 'A lowercase m has three downstrokes, so M is 3.',
      },
      {
        type: 'check',
        title: 'Another one',
        question: 'Which sound goes with 7?',
        choices: ['L', 'K or G', 'P or B'],
        answer: 1,
        explain: 'You can draw a K with two 7s. G is a "hard" sound like K, so it\'s 7 too.',
      },
      {
        type: 'explain',
        title: 'Only the sounds count',
        body: `<ul><li>Vowels (<b>a, e, i, o, u</b>) and <b>w, h, y</b> are free. Use them to glue sounds into words.</li>
<li>It's about <strong>sound, not spelling</strong>. The c in "cat" sounds like k, so it's 7.</li>
<li>Double letters make one sound: "bell" is B-L, so 95.</li>
<li>Silent letters don't count: "knee" is just N, so 2.</li></ul>`,
      },
      { type: 'walkthrough', title: 'Decode a word', solver: 'phoneticWord', args: ['M3 oo N2'] },
      { type: 'walkthrough', title: 'A longer word', solver: 'phoneticWord', args: ['L5 a M3 P9'] },
      {
        type: 'explain',
        title: 'Now go the other way',
        body: `<p>To remember a number, find a word with the right sounds. For <b>71</b> you need K/G then T/D: <b>cat</b>, <b>kite</b> or <b>goat</b>.</p>
<p>Then picture something silly with it. To remember a locker code of 71-32, imagine a <b>cat</b> on the <b>moon</b>.</p>`,
        tip: 'You can use this to remember the middle of a long calculation too. Hold a word instead of a number.',
      },
      { type: 'try', title: 'Your turn: decode these words', solver: 'phoneticWord', count: 3 },
    ],
  },

  {
    id: 'mental_workspace',
    title: 'Holding Numbers in Your Head',
    tagline: 'How to keep track of the middle of a long calculation.',
    level: 'Intermediate',
    minutes: 8,
    quiz: 'addMethod',
    blocks: [
      {
        type: 'explain',
        title: 'Your mental notepad is small',
        body: `<p>Most people can only hold about <strong>four things</strong> in their head at once. So the trick is to hold <strong>whole numbers</strong>, not lots of separate digits.</p>
<p>"3,220" is one thing to remember. "3, 2, 2, 0, carry the 1" is five.</p>`,
      },
      {
        type: 'explain',
        title: 'The addition method',
        body: `<p>Here's a way to multiply that only ever needs one number held. Split the <strong>second</strong> number into tens and ones:</p>
<div class="worked"><p><b>46 × 13</b> = 46 × 10 + 46 × 3</p><p>46 × 10 = <b>460</b> (hold it)</p><p>46 × 3 = <b>138</b></p><p>460 + 138 = <b>598</b></p></div>`,
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'addMethod', args: [46, 13], body: 'Keep an eye on the bubble: that\'s all you need to remember at each point.' },
      {
        type: 'check',
        title: 'Quick check',
        question: 'Working out 46 × 13, what should you be holding after the first step?',
        choices: ['The digits 4, 6, 1 and 3', '460', 'Nothing yet'],
        answer: 1,
        explain: 'Hold the whole number 460 while you work out 46 × 3. One number, not four digits.',
      },
      {
        type: 'explain',
        title: 'Three habits that help',
        body: `<ol><li><strong>Say it.</strong> Quietly repeating the number you're holding keeps it fresh.</li>
<li><strong>Do the hard part first.</strong> Get the big multiplication done while your head is clear, then add the easy part.</li>
<li><strong>Estimate.</strong> 46 × 73 is about 50 × 70 = 3,500. If your answer is 33,580, you know something went wrong.</li></ol>`,
      },
      { type: 'walkthrough', title: 'A bigger one', solver: 'addMethod', args: [46, 73] },
      { type: 'try', title: 'Your turn', solver: 'addMethod', count: 3 },
    ],
  },

  {
    id: 'day_of_week',
    title: 'Day of the Week',
    tagline: 'Find the weekday of any date from 1900 to 2099.',
    level: 'Advanced',
    minutes: 15,
    quiz: 'dayOfWeek',
    blocks: [
      {
        type: 'explain',
        title: 'The doomsday',
        body: `<p>Here's a surprising fact: in any year, <b>4/4, 6/6, 8/8, 10/10 and 12/12</b> all fall on the <strong>same day of the week</strong>.</p>
<p>That day is called the year's <strong>doomsday</strong>. (It's just a name. Nothing bad happens!) In 2026 the doomsday is a Saturday, so April 4, June 6, August 8, October 10 and December 12, 2026 are all Saturdays.</p>
<p>Once you know the doomsday, you can work out any date in that year.</p>`,
      },
      {
        type: 'explain',
        title: 'One doomsday date in every month',
        body: `<table class="codes"><tbody>${doomRows}</tbody></table>
<p>The even months are doubles. For the odd months, remember <b>"I work 9 to 5 at the 7-Eleven"</b>: 5/9, 9/5, 7/11 and 11/7.</p>`,
      },
      {
        type: 'check',
        title: 'Quick check',
        question: 'Which of these is a doomsday date in July?',
        choices: ['July 4', 'July 11', 'July 7'],
        answer: 1,
        explain: '7/11, like the 7-Eleven store.',
      },
      {
        type: 'explain',
        title: 'Using the doomsday',
        body: `<p>To find the weekday of a date:</p>
<ol><li>Find the month's doomsday date.</li><li>Count how many days apart they are.</li><li>Take out whole weeks (7s), then count on from the doomsday.</li></ol>
<div class="worked"><p><b>July 4, 2026</b> (doomsday: Saturday)</p><p>July 11 is a Saturday.</p><p>July 4 is 7 days earlier: exactly one week.</p><p>So July 4, 2026 is a <b>Saturday</b> too.</p></div>`,
      },
      {
        type: 'explain',
        title: "Finding a year's doomsday",
        body: `<ol><li>Start from the century's day: <strong>1900s → Wednesday</strong>, <strong>2000s → Tuesday</strong>.</li>
<li>Take the last two digits of the year. Add how many 4s fit into it.</li>
<li>Take out the 7s, and count on that many days.</li></ol>
<div class="worked"><p><b>2026</b>: 26 + 6 (six 4s fit into 26) = 32</p><p>32 is four 7s (28) with <b>4</b> left over.</p><p>Tuesday + 4 days = <b>Saturday</b></p></div>`,
        why: `<p>Every year moves the calendar on by one day (365 is 52 weeks and 1 day), and every leap year moves it one extra. So the last two digits count the years, and the number of 4s counts the leap days.</p>`,
      },
      { type: 'walkthrough', title: 'The whole thing, step by step', solver: 'dayOfWeek', args: [2026, 7, 4] },
      { type: 'walkthrough', title: 'The day of the Moon landing', solver: 'dayOfWeek', args: [1969, 7, 20] },
      { type: 'try', title: 'Your turn', solver: 'dayOfWeek', count: 2, body: 'This is the hardest lesson. Use the guide as much as you like.' },
    ],
  },

  {
    id: 'multiples_11',
    title: 'Multiply by 11',
    tagline: 'Split the digits and put their sum in the middle.',
    level: 'Beginner',
    minutes: 5,
    quiz: 'times11',
    blocks: [
      {
        type: 'explain',
        title: 'Split and add',
        body: `<p>To multiply a two-digit number by 11, <strong>pull its digits apart</strong> and put their <strong>sum in the middle</strong>.</p>
<div class="worked"><p><b>35 × 11</b></p><p>3 _ 5, and 3 + 5 = 8</p><p>So the answer is <b>385</b>.</p></div>`,
        why: `<p>35 × 11 is 35 × 10 + 35 = 350 + 35. Line them up and the middle digit is 5 + 3, the two digits added together.</p>`,
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'times11', args: [35] },
      {
        type: 'check',
        title: 'Quick check',
        question: 'What is 42 × 11?',
        choices: ['462', '426', '4,211'],
        answer: 0,
        explain: '4 _ 2, and 4 + 2 = 6 goes in the middle: 462.',
      },
      {
        type: 'explain',
        title: 'When the middle is 10 or more',
        body: `<p>If the two digits add up to 10 or more, only the last digit goes in the middle. <strong>Carry the 1</strong> to the first digit.</p>
<div class="worked"><p><b>85 × 11</b>: 8 + 5 = 13</p><p>Put 3 in the middle, and the 8 becomes 9.</p><p>So the answer is <b>935</b>.</p></div>`,
      },
      { type: 'walkthrough', title: 'Watch it step by step', solver: 'times11', args: [85] },
      { type: 'try', title: 'Your turn', solver: 'times11', count: 3 },
    ],
  },
]

export const LESSON_BY_ID = Object.fromEntries(LESSONS.map((l, i) => [l.id, { ...l, number: i + 1 }]))
