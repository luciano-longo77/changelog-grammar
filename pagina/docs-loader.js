'use strict';
// docs-loader.js
// Carica i contenuti HTML pre-confezionati da costruisci.py (che converte MD -> HTML)
// e gestisce la navigazione tra i documenti.

const DOCS = [
    { id: 'readme', titolo: 'README', path: 'docs/readme.html' },
    { id: 'regole', titolo: 'Le regole', path: 'docs/regole.html' },
    { id: 'sintassi', titolo: 'Sintassi della voce', path: 'docs/sintassi-della-voce.html' },
    { id: 'scheda', titolo: 'Scheda del repository', path: 'docs/scheda.html' },
    { id: 'pubblicazione', titolo: 'Guida alla pubblicazione', path: 'docs/pubblicazione.html' },
    { id: 'prove', titolo: 'Prove di falsificabilità e tenuta', path: 'docs/prove.html' }
];

let currentDocId = null;

function initDocs() {
    const menu = document.getElementById('menu-docs');
    if (!menu) return;

    // Genera il menu
    menu.innerHTML = '';
    DOCS.forEach(doc => {
        const li = document.createElement('li');
        const a = document.createElement('a');
        a.href = '#' + doc.id;
        a.textContent = doc.titolo;
        a.className = 'menu-item';
        a.dataset.docId = doc.id;
        // Il clic cambia solo l'àncora dell'indirizzo: la cronologia del browser riceve una voce
        // sola, e il documento si carica dall'evento hashchange.
        li.appendChild(a);
        menu.appendChild(li);
    });

    // Carica il primo documento o quello dall'hash
    const hash = window.location.hash.replace('#', '');
    const initialDoc = DOCS.find(d => d.id === hash) ? hash : DOCS[0].id;
    loadDoc(initialDoc);
}

async function loadDoc(id) {
    const doc = DOCS.find(d => d.id === id);
    if (!doc) return;

    const viewer = document.getElementById('doc-viewer');
    viewer.innerHTML = '<p>Caricamento...</p>';
    
    try {
        // Fetch del file HTML generato da costruisci.py
        const response = await fetch(doc.path);
        if (!response.ok) throw new Error(`Impossibile caricare ${doc.path}`);
        let htmlContent = await response.text();

        // Post-processing dei link interni ai .md
        // I link nei file MD originali (es. [testo](file.md)) devono diventare link interni alla SPA
        // I link a file esterni (es. LICENSE) devono puntare a GitHub
        
        htmlContent = processLinks(htmlContent);

        viewer.innerHTML = htmlContent;
        currentDocId = id;
        updateActiveMenu(id);
        
        // Scroll to top
        document.getElementById('contenuto-docs').scrollTop = 0;
        
    } catch (err) {
        viewer.innerHTML = `<p class="errore-doc">Errore nel caricamento della documentazione: ${err.message}</p>`;
    }
}

function processLinks(html) {
    // Sostituisce i link relativi ai .md con link interni (#id)
    // Mappa semplice: README.md -> #readme, ecc.
    const mdMap = {
        'README.md': '#readme',
        'docs/regole.md': '#regole',
        'docs/sintassi-della-voce.md': '#sintassi',
        'docs/scheda.md': '#scheda',
        'docs/pubblicazione.md': '#pubblicazione',
        'docs/prove.md': '#prove'
    };

    // Regex per trovare anchor tag
    // Nota: questa è una soluzione rapida. In produzione si userebbe DOMParser.
    let processedHtml = html.replace(/<a\s+([^>]*?)href="([^"]*)"([^>]*?)>/gi, (match, p1, href, p3) => {
        let newHref = href;
        
        // Link a file .md locali
        for (const [file, target] of Object.entries(mdMap)) {
            if (href.endsWith(file) || href.includes('/' + file)) {
                newHref = target;
                break;
            }
        }
        
        // Link a file non-md (scripts, odd, etc.) -> GitHub
        if (newHref === href && !href.startsWith('http') && !href.startsWith('#') && !href.startsWith('mailto')) {
             // Verifica se sembra un percorso file locale del repo
             if (/\.(py|xml|json|sch|odd|cff|txt|md)$/.test(href) || href.startsWith('esempi/') || href.startsWith('scripts/') || href.startsWith('odd/') || href.startsWith('schematron/')) {
                 newHref = 'https://github.com/luciano-longo77/changelog-grammar/blob/main/' + href;
             }
        }

        return `<a ${p1} href="${newHref}" ${p3}>`;
    });

    return processedHtml;
}

function updateActiveMenu(id) {
    document.querySelectorAll('.menu-item').forEach(item => {
        item.classList.remove('active');
        if (item.dataset.docId === id) {
            item.classList.add('active');
        }
    });
}

window.addEventListener('hashchange', () => {
    const hash = window.location.hash.replace('#', '');
    // Senza àncora (ritorno all'indirizzo iniziale) si mostra il primo documento
    const id = hash === '' ? DOCS[0].id : hash;
    if (DOCS.some(d => d.id === id)) {
        loadDoc(id);
        updateActiveMenu(id);
    }
});

document.addEventListener('DOMContentLoaded', initDocs);
