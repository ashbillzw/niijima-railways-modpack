const icons={
  cube:'M12 2 22 7v10l-10 5-10-5V7z M2 7l10 5 10-5M12 12v10M7 5l10 5v4',
  panel:'M3 4h18v16H3z M10 4v16',
  hanger:'M9 6a3 3 0 1 1 3 3v2L2 17v2h20v-2l-10-6',
  mark:'M2 19 8 5l4 8 4-8 6 14M8 19l4-6 4 6',
  star:'M13 2l2 7 7 1-6 4 1 8-6-5-8 4 4-8-5-5 8 1z',
  spark:'M12 1Q13 11 22 12Q13 13 12 23Q11 13 2 12Q11 11 12 1Z',
  flower:'M12 12C-5 -1 29 -1 12 12C25 -5 25 29 12 12C29 25 -5 25 12 12C-1 29 -1 -5 12 12Z',
  grid:'M4 4h16v16H4z M4 9.4h16M4 14.6h16M9.4 4v16M14.6 4v16',
  light:'M12 3a9 9 0 1 1 0 18 9 9 0 1 1 0-18M12 3v18M15 5v14M18 7v10',
  layers:'m2 7 10-5 10 5-10 5z M2 12l10 5 10-5M2 17l10 5 10-5',
  save:'M12 2v13m-5-5 5 5 5-5M3 15v5h18v-5',
  head:'M3 8V3h5M16 3h5v5m0 8v5h-5m-8 0H3v-5 M12 6a3 3 0 1 1 0 6 3 3 0 1 1 0-6M7 18q.5-4 5-4t5 4',
  fit:'M9 4H4v5m11-5h5v5m0 6v5h-5M4 15v5h5M9 9h6v6H9z',
  plus:'M5 12h14M12 5v14',minus:'M5 12h14',
  tune:'M3 7h5m4 0h9M3 17h9m4 0h5M8 5h4v4H8zM12 15h4v4h-4z',
  mouse:'M6 9a6 6 0 0 1 12 0v6a6 6 0 0 1-12 0zM12 7v3',
};
const view={front:'M6 9h12v12H6z',back:'M6 3h12v6H6z',left:'M2 6h6v12H2z',right:'M16 6h6v12h-6z'};
function icon(name){
  if(name==='ribbon')return '<svg viewBox="0 0 32 32"><path d="M15 15C-2 -10-4 29 15 17 9 23 10 25 4 28 18 25 13 16 17 15 34-10 36 29 17 17c6 6 5 8 11 11-14-3-9-12-13-13Z"/></svg>';
  const side=view[name];
  const shape=side?'<rect x="2" y="3" width="20" height="18" rx="2"/><path fill="currentColor" fill-opacity=".45" d="'+side+'"/>':'<path d="'+icons[name]+'"/>';
  return '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+shape+'</svg>';
}
module.exports = icon;
