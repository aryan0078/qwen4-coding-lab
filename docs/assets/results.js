const $ = s => document.querySelector(s);
const repo = 'https://github.com/aryan0078/qwen4-coding-lab';
const menu = $('.menu'), nav = $('#nav');
const toggle = open => { nav.classList.toggle('show', open); menu.setAttribute('aria-expanded', open); };
menu.onclick = () => toggle(!nav.classList.contains('show'));
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && nav.classList.contains('show')) { toggle(false); menu.focus(); }
});
const element = (tag, text = '', className = '') => {
  const el = document.createElement(tag);
  el.textContent = text;
  if (className) el.className = className;
  return el;
};
const number = n => n.toLocaleString('en-US');
const score = (passed, tasks) => passed + '/' + tasks + ' · ' + (100 * passed / tasks).toFixed(1) + '%';

function show(data) {
  const suites = [['Core-v2', data.core], ['Hard-v1', data.hard], ['HumanEval+', data.open]];
  const runs = suites.flatMap(([suite, s]) => s.runs.map(r => ({...r, suite, tasks: s.tasks})));
  runs.sort((a, b) => b.utc.localeCompare(a.utc));
  const stats = [
    ['Published runs', runs.length],
    ['Contributors', new Set(runs.map(r => r.author.toLowerCase())).size],
    ['Model answers graded', runs.reduce((n, r) => n + r.tasks, 0)],
    ['Tasks available', suites.reduce((n, [, s]) => n + s.tasks, 0)]
  ];
  $('#stats').replaceChildren(...stats.map(([label, value]) => {
    const item = element('div');
    item.append(element('dt', label), element('dd', number(value)));
    return item;
  }));
  $('#state').textContent = runs.length ? 'Latest run: ' + runs[0].utc.slice(0, 10) + ' UTC' : 'No runs published yet.';

  $('#suites').replaceChildren(...suites.map(([name, s]) => {
    const tr = element('tr');
    // Hard-v1 varies a lot between runs, so show the average per model and author, never the luckiest run.
    const groups = Object.values(s.runs.reduce((all, r) => {
      (all[name === 'Hard-v1' ? r.author + r.model : r.id] ||= []).push(r);
      return all;
    }, {}));
    const mean = g => g.reduce((n, r) => n + r.passed, 0) / g.length;
    const top = groups.sort((a, b) => mean(b) - mean(a))[0];
    const best = !top ? 'No runs yet' : top.length === 1 ? score(top[0].passed, s.tasks) :
      (100 * mean(top) / s.tasks).toFixed(1) + '% · average of ' + top.length + ' runs';
    for (const text of [name, number(s.tasks), number(s.cases), number(s.runs.length), best]) tr.append(element('td', text));
    return tr;
  }));

  const pairs = data.core.runs.filter(r => r.opus != null);
  if (pairs.length) {
    const gap = r => Math.abs(r.passed - r.opus);
    const r = pairs.sort((a, b) => gap(a) - gap(b))[0];
    $('#gap').textContent = 'The closest matched run is by ' + r.author + ': ' + r.passed + '/' + data.core.tasks +
      ' against ' + r.opus + '/' + data.core.tasks + ' for Opus 5.5 on the same core-v2 tasks.' + (r.opus === data.core.tasks ? ' Opus solved every task, so the real gap may be larger.' : '') +
      (r.opus_via ? ' Opus ran through ' + r.opus_via + ', not the API.' : '');
  } else {
    $('#gap').textContent = 'We don’t know yet. Nobody has published a run with Qwen4 and Opus 5.5 on the same lab tasks. The gap will appear here when someone does.';
  }

  const hard = data.hard.runs.find(r => r.opus != null);
  if (hard) {
    const easier = $('#gap').textContent;
    const same = data.hard.runs.filter(r => r.author === hard.author && r.model === hard.model);
    const total = same.reduce((n, r) => n + r.passed, 0);
    const answers = same.length * data.hard.tasks, behind = total / answers < hard.opus / data.hard.tasks;
    $('#gap').replaceChildren(element('strong', behind ? 'Not at Opus level.' : 'Harder tasks.'), ' On the ' + data.hard.tasks + ' harder tasks, ' + hard.model +
      ' got ' + total + ' of ' + answers + ' answers right over ' + same.length + (same.length === 1 ? ' run' : ' runs') + '. Opus 5.5 got ' + hard.opus + ' of ' + data.hard.tasks +
      ' in one run. ' + easier);
  }

  $('#all').replaceChildren(...runs.map(r => {
    const line = element('article', '', 'runrow'), handle = r.author.slice(1);
    const who = element('div'), author = element('a', r.author, 'link');
    author.href = 'https://github.com/' + encodeURIComponent(handle);
    who.append(author, element('small', r.utc.slice(0, 10) + ' UTC'));
    const config = element('div');
    config.append(element('b', r.model), element('small', r.hardware + (r.reasoning ? ' · Reasoning: ' + r.reasoning : '') + ' · ' + number(r.limit) + '-token limit'));
    const result = element('div', '', 'rscore');
    result.append(element('b', score(r.passed, r.tasks)), element('small', r.suite));
    const evidence = element('a', 'Evidence ', 'link');
    evidence.href = repo + '/tree/main/reports/' + encodeURIComponent(handle.toLowerCase()) + '/' + encodeURIComponent(r.id);
    evidence.append($('.small svg').cloneNode(true));
    line.append(who, config, result, evidence);
    return line;
  }));
}

live(show, () => {
  $('#state').textContent = 'Results could not be loaded. The reports are still available on GitHub.';
  $('#gap').textContent = 'Results could not be loaded.';
});
