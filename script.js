const riskScore = document.getElementById('riskScore');
const riskFill = document.getElementById('riskFill');
const statusText = document.getElementById('statusText');
const actionText = document.getElementById('actionText');
const simulateBtn = document.getElementById('simulateBtn');
const resetBtn = document.getElementById('resetBtn');

function setRisk(level) {
  const mapping = {
    low: { label: 'LOW', width: '20%', color: 'linear-gradient(90deg, #3dd598, #7cffc0)', message: 'Monitoring normal activity...' },
    medium: { label: 'MEDIUM', width: '55%', color: 'linear-gradient(90deg, #f0b429, #ffd56b)', message: 'Suspicious behavior detected: high export volume.' },
    high: { label: 'HIGH', width: '90%', color: 'linear-gradient(90deg, #ff5d5d, #ff8a8a)', message: 'Threat response active: action blocked.' }
  };

  const data = mapping[level];
  riskScore.querySelector('span').textContent = data.label;
  riskFill.style.width = data.width;
  riskFill.style.background = data.color;
  statusText.textContent = data.message;
}

simulateBtn.addEventListener('click', () => {
  setRisk('medium');
  actionText.textContent = 'Risky bulk export detected. Export blocked and admin notified.';
  setTimeout(() => setRisk('high'), 1500);
  setTimeout(() => {
    actionText.textContent = 'Adaptive policy applied: MFA required, export job paused, security alert created.';
  }, 2200);
});

resetBtn.addEventListener('click', () => {
  setRisk('low');
  actionText.textContent = 'No action taken yet.';
});

setRisk('low');
