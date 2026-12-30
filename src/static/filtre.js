// Recherche dans le registre. Sans JavaScript, la page affiche simplement tout.
const boite = document.querySelector('.filtre');
const mot = document.getElementById('mot');
const cert = document.getElementById('cert');
const reste = document.getElementById('reste');
const lignes = [...document.querySelectorAll('.registre tbody tr')];
const plat = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[\u00a0\u202f]/g, ' ').toLowerCase();
const textes = lignes.map((l) => plat(l.closest('table').caption.textContent + ' ' + l.textContent));

function filtrer() {
  const m = plat(mot.value.trim());
  let vus = 0;
  lignes.forEach((l, i) => {
    const ok = (!m || textes[i].includes(m)) && (!cert.value || l.dataset.t === cert.value);
    l.hidden = !ok;
    vus += ok;
  });
  document.querySelectorAll('.registre table').forEach((t) => {
    t.hidden = !t.querySelector('tbody tr:not([hidden])');
  });
  reste.textContent = vus === lignes.length ? '' : vus === 0 ? 'Aucun chiffre ne correspond.' : `${vus} sur ${lignes.length}`;
}
boite.hidden = false;
mot.addEventListener('input', filtrer);
cert.addEventListener('change', filtrer);
