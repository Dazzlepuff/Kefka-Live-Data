const btn = document.querySelector("#hatch");
const result = document.querySelector("#result");
const uuid = () => {
  const b = crypto.getRandomValues(new Uint8Array(16));
  b[6] = (b[6] & 15) | 64;
  b[8] = (b[8] & 63) | 128;
  const h = Array.from(b, v => v.toString(16).padStart(2, "0")).join("");
  return [h.slice(0,8),h.slice(8,12),h.slice(12,16),h.slice(16,20),h.slice(20)].join("-");
};
const player = localStorage.farmerId || uuid();
localStorage.farmerId = player;
const api = "/api/farms/" + player;
const census = new URL(location.origin);
census.port = "8050";
document.querySelector("#census").href = census.href;
let busy = false;

function render(farm) {
  document.querySelector("#coins").textContent = farm.coins;
  document.querySelector("#rate").textContent = "(+" + farm.rate + "/sec)";
  document.querySelectorAll("[data-breed]").forEach(card => {
    card.textContent = (farm.collection[card.dataset.breed] || 0) + " hatched";
  });
}
async function poll() {
  if (busy) return;
  const res = await fetch(api);
  if (!res.ok) throw new Error("Could not open farm");
  const state = await res.json();
  if (!busy) render(state);
}
btn.onclick = async () => {
  busy = true;
  btn.disabled = true;
  const id = sessionStorage.pendingEgg || uuid();
  sessionStorage.pendingEgg = id;
  try {
    const res = await fetch(api + "/hatches", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({id})});
    const data = await res.json();
    if (res.ok || res.status === 409) delete sessionStorage.pendingEgg;
    if (!res.ok) throw new Error(data.error || "Try that egg again.");
    render(data.farm);
    result.textContent = "You hatched a " + data.event.breed + "! (" + data.event.rarity + ")";
  } catch (err) { result.textContent = err.message; }
  finally { busy = false; btn.disabled = false; }
};
poll().then(() => {
  btn.disabled = false;
  result.textContent = "Your first egg is ready.";
  setInterval(() => poll().catch(() => {}), 2000);
}).catch(() => { result.textContent = "Refresh to reconnect to your farm."; });
