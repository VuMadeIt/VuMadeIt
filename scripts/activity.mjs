// Lists the public repos I worked on most recently, between the activity markers in README.md.
import { readFileSync, writeFileSync } from 'node:fs';

const user = 'VuMadeIt';
const api = async (path) => {
  const res = await fetch(`https://api.github.com${path}`, {
    headers: { accept: 'application/vnd.github+json', authorization: `Bearer ${process.env.GITHUB_TOKEN}` },
  });
  if (res.status === 409) return []; // empty repo
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
};

const repos = (await api(`/users/${user}/repos?sort=pushed&per_page=30`))
  .filter((r) => !r.fork && !r.archived && r.name !== user && r.description);

const rows = [];
for (const r of repos) {
  // scheduled bots push too, so date each repo by its last human commit
  const commits = await api(`/repos/${r.full_name}/commits?per_page=100`);
  const last = commits.find((c) => c.author?.type !== 'Bot' && !/bot/i.test(c.commit.author.name));
  if (last) rows.push({ ...r, date: last.commit.author.date });
}
rows.sort((a, b) => b.date.localeCompare(a.date));

const day = (d) => new Date(d).toLocaleDateString('en-CA', { month: 'long', day: 'numeric', timeZone: 'America/Toronto' });
const list = rows.slice(0, 5).map((r) => `- **[${r.name}](${r.html_url})**, ${day(r.date)}. ${r.description}`).join('\n');
if (!list) throw new Error('No repos found, leaving the README alone');

const readme = readFileSync('README.md', 'utf8');
writeFileSync('README.md', readme.replace(/(<!-- activity:start -->)[\s\S]*(<!-- activity:end -->)/, (_, a, b) => `${a}\n${list}\n${b}`));
