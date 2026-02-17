const API_URL = 'http://localhost:5000/api';
let currentMatches = [];
let currentFilter = 'all';
let currentLeague = '';

const matchesList = document.getElementById('matches-list');
const matchesCount = document.getElementById('matches-count');
const filterButtons = document.querySelectorAll('.filter-btn');
const leagueFilter = document.getElementById('league-filter');
const modal = document.getElementById('prediction-modal');
const closeBtn = document.querySelector('.close');
const predictionContent = document.getElementById('prediction-content');

filterButtons.forEach(btn => {
    btn.addEventListener('click', (e) => {
        filterButtons.forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');
        currentFilter = e.target.dataset.filter;
        renderMatches();
    });
});

leagueFilter.addEventListener('change', (e) => {
    currentLeague = e.target.value;
    renderMatches();
});

closeBtn.addEventListener('click', () => {
    modal.classList.remove('show');
});

window.addEventListener('click', (e) => {
    if (e.target == modal) {
        modal.classList.remove('show');
    }
});

document.addEventListener('DOMContentLoaded', () => {
    loadMatches();
    setInterval(loadMatches, 5 * 60 * 1000);
});

async function loadMatches() {
    try {
        const response = await fetch(`${API_URL}/matches/next-3-days`);
        const data = await response.json();
        
        currentMatches = data.matches;
        matchesCount.textContent = `${data.live_count} en direct · ${data.upcoming_count} à venir`;
        
        renderMatches();
    } catch (error) {
        console.error('Erreur chargement matchs:', error);
        matchesList.innerHTML = '<p style="color: red; text-align: center;">Erreur lors du chargement des matchs</p>';
    }
}

function renderMatches() {
    let filteredMatches = currentMatches;

    if (currentFilter === 'live') {
        filteredMatches = filteredMatches.filter(m => m.status === 'live');
    } else if (currentFilter === 'upcoming') {
        filteredMatches = filteredMatches.filter(m => m.status === 'upcoming');
    }

    if (currentLeague) {
        filteredMatches = filteredMatches.filter(m => m.league_id === currentLeague);
    }

    if (filteredMatches.length === 0) {
        matchesList.innerHTML = '<p style="text-align: center; color: #5f6368; padding: 40px;">Aucun match disponible</p>';
        return;
    }

    matchesList.innerHTML = filteredMatches.map(match => createMatchCard(match)).join('');
    
    document.querySelectorAll('.match-card').forEach((card, index) => {
        card.addEventListener('click', () => showPredictionModal(filteredMatches[index]));
    });
}

function createMatchCard(match) {
    const statusClass = match.status === 'live' ? 'live' : 'upcoming';
    const statusText = match.status === 'live' ? '🔴 EN DIRECT' : '📅 À VENIR';
    const date = new Date(match.match_date);
    const timeStr = date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
    const dateStr = date.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' });

    let predictionHtml = '';
    if (match.prediction) {
        const pred = match.prediction;
        const reliability = getReliabilityClass(pred.reliability_score);
        const reliabilityBadge = getReliabilityBadgeText(pred.reliability_score);
        const confidencePercent = Math.round(pred.confidence * 100);

        predictionHtml = `
            <div class="match-prediction">
                <div class="prediction-header">
                    <span class="prediction-market">Marché : <strong>${formatMarketType(pred.market_type)}</strong></span>
                    <span class="reliability-badge ${reliability}">${reliabilityBadge}</span>
                </div>
                <div class="prediction-outcome">
                    <div class="outcome-badge win">${pred.predicted_outcome}</div>
                    <div class="confidence-bar">
                        <div class="confidence-bar-container">
                            <div class="confidence-bar-fill" style="width: ${confidencePercent}%"></div>
                        </div>
                        <span class="confidence-text">${confidencePercent}%</span>
                    </div>
                </div>
            </div>
        `;
    } else {
        predictionHtml = `
            <div class="match-prediction">
                <p style="color: #5f6368; text-align: center;">Cliquez pour voir la prédiction IA</p>
            </div>
        `;
    }

    return `
        <div class="match-card">
            <span class="match-status ${statusClass}">${statusText}</span>
            
            <div class="match-info">
                <div class="team">
                    <div class="team-logo">⚽</div>
                    <div class="team-name">${match.home_team.name}</div>
                    <div class="team-rank">#${match.home_team.ranking || '?'}</div>
                </div>
                
                <div class="vs-section">
                    <div class="vs-time">${timeStr}</div>
                    <div class="vs-league">${match.league}</div>
                    <div class="vs-date">${dateStr}</div>
                </div>
                
                <div class="team">
                    <div class="team-logo">⚽</div>
                    <div class="team-name">${match.away_team.name}</div>
                    <div class="team-rank">#${match.away_team.ranking || '?'}</div>
                </div>
            </div>
            
            ${predictionHtml}
            
            <button class="view-details-btn">Voir la prédiction détaillée</button>
        </div>
    `;
}

async function showPredictionModal(match) {
    try {
        const response = await fetch(`${API_URL}/predictions/auto/${match.id}`);
        const predictionData = await response.json();

        const predictionHtml = `
            <div class="prediction-details">
                <h2 style="margin-bottom: 20px; color: var(--primary);">
                    ${match.home_team.name} vs ${match.away_team.name}
                </h2>

                <div class="detail-section">
                    <h3>🤖 Prédiction IA Sélectionnée</h3>
                    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 12px;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                            <div>
                                <div style="font-size: 0.9em; opacity: 0.9;">Marché choisi</div>
                                <div style="font-size: 1.5em; font-weight: 700;">${formatMarketType(predictionData.best_market)}</div>
                            </div>
                            <div style="text-align: right;">
                                <div style="font-size: 0.9em; opacity: 0.9;">Fiabilité</div>
                                <div style="font-size: 1.8em; font-weight: 700;">${Math.round(predictionData.reliability_score * 100)}%</div>
                            </div>
                        </div>
                        
                        <div style="background: rgba(255,255,255,0.1); padding: 15px; border-radius: 8px;">
                            <div style="font-size: 0.9em; opacity: 0.9; margin-bottom: 8px;">PRÉDICTION</div>
                            <div style="font-size: 2.5em; font-weight: 700;">${predictionData.prediction}</div>
                            <div style="font-size: 1.1em; margin-top: 10px;">Confiance : <strong>${Math.round(predictionData.confidence * 100)}%</strong></div>
                        </div>
                    </div>
                </div>

                <div class="detail-section">
                    <h3>📊 Analyse des Autres Marchés</h3>
                    <div class="markets-grid">
                        ${Object.entries(predictionData.all_markets || {}).map(([market, perf]) => `
                            <div class="market-item">
                                <div class="market-name">${formatMarketType(market)}</div>
                                <div class="market-accuracy">
                                    Précision : ${Math.round((perf.accuracy || 0) * 100)}%
                                </div>
                                <div style="font-size: 0.85em; color: #5f6368; margin-top: 8px;">
                                    Prédictions : ${perf.total_predictions || 0}
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>

                <div class="detail-section">
                    <h3>🎯 Raison du Choix</h3>
                    <p style="color: #5f6368; line-height: 1.6;">
                        ${predictionData.reasoning.selection_reason || 'Le bot a analysé toutes les données disponibles pour sélectionner le marché offrant la meilleure probabilité de succès.'}
                    </p>
                </div>

                <div class="detail-section">
                    <h3>⚠️ Disclaimer</h3>
                    <p style="color: #5f6368; font-size: 0.9em; line-height: 1.6;">
                        Les prédictions sont basées sur des analyses statistiques. Jouez responsablement et dans les limites de vos moyens financiers.
                    </p>
                </div>
            </div>
        `;

        predictionContent.innerHTML = predictionHtml;
        modal.classList.add('show');
    } catch (error) {
        console.error('Erreur prédiction:', error);
        predictionContent.innerHTML = '<p style="color: red; text-align: center;">Erreur lors de la récupération de la prédiction</p>';
        modal.classList.add('show');
    }
}

function formatMarketType(market) {
    const marketNames = {
        '1x2': '1N2',
        'over_under': 'Over/Under',
        'btts': 'BTTS (Both Teams)',
        'handicap': 'Handicap',
        'corners': 'Corners',
        'cards': 'Cartons Jaunes',
        'own_goals': 'Own Goals'
    };
    return marketNames[market] || market;
}

function getReliabilityClass(score) {
    if (score >= 0.85) return 'reliability-ultra';
    if (score >= 0.70) return 'reliability-high';
    if (score >= 0.55) return 'reliability-moderate';
    return 'reliability-low';
}

function getReliabilityBadgeText(score) {
    if (score >= 0.85) return '✓✓✓ Ultra Fiable';
    if (score >= 0.70) return '✓✓ Fiable';
    if (score >= 0.55) return '✓ Modéré';
    return 'Faible';
}