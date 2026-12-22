const ideas = [
  {name:"Desk weather station", brief:"I want a small USB-powered desk display that shows the temperature, humidity, and air pressure in my room."},
  {name:"Focus timer", brief:"I want a desk timer with a dial to set my focus time and a gentle chime that tells me when to take a break."},
  {name:"Mini speaker", brief:"I want a small USB-powered speaker that can play music from my phone, with a dial for the volume."}
];
const art = document.querySelector("#art");
let current = 0;
function showIdea(index) {
  current = (index + ideas.length) % ideas.length;
  if (art.childElementCount) art.classList.add("change");
  art.innerHTML = drawing(current);
  document.querySelector("#caption").innerHTML =
    `<span>Fig. 0${current + 1}</span><strong>${ideas[current].name}</strong>`;
}
document.querySelector("#prev").onclick = () => showIdea(current-1);
document.querySelector("#next").onclick = () => showIdea(current+1);
showIdea(0);

const menu = document.querySelector(".menu");
const nav = document.querySelector("#nav");
function toggleMenu(open) {
  menu.setAttribute("aria-expanded", String(open));
  nav.classList.toggle("open", open);
}
menu.onclick = () => toggleMenu(!nav.classList.contains("open"));
document.addEventListener("click", event => {
  if (!menu.contains(event.target)) toggleMenu(false);
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && nav.classList.contains("open")) {
    toggleMenu(false);
    menu.focus();
  }
});

const steps = document.querySelectorAll(".steps button");
const scenes = document.querySelectorAll(".scene");
const advance = document.querySelector("#advance");
function showStep(index) {
  steps.forEach((button, i) => {
    button.setAttribute("aria-expanded", String(i === index));
    document.getElementById(button.getAttribute("aria-controls")).hidden = i !== index;
    scenes[i].hidden = i !== index;
  });
  advance.firstChild.textContent = index === steps.length-1 ? "Start over " : "Next step ";
  advance.onclick = () => showStep((index+1) % steps.length);
}
steps.forEach((button, i) => button.onclick = () => showStep(i));
document.querySelector("#demo").onclick = () => showStep(0);
showStep(0);

const dialog = document.querySelector("dialog");
const form = dialog.querySelector("form");
const idea = document.querySelector("#idea");
const suggest = document.querySelector("#suggest");
const review = document.querySelector("#review");
const download = document.querySelector("#download");
function showReview(ready) {
  form.hidden = ready;
  review.hidden = !ready;
  document.querySelector("#title").textContent = ready ? "Your project brief" : "What do you want to make?";
  dialog.scrollTop = 0;
  (ready ? download : idea).focus({preventScroll:true});
}

document.querySelectorAll(".start").forEach(button => {
  button.onclick = () => {
    suggest.textContent = "Try the " + ideas[current].name.toLowerCase() + " idea";
    dialog.showModal();
    showReview(false);
  };
});
dialog.querySelector(".close").onclick = () => dialog.close();
dialog.onclick = event => {
  if (event.target !== dialog) return;
  const box = dialog.getBoundingClientRect();
  if (event.clientX < box.left || event.clientX > box.right ||
      event.clientY < box.top || event.clientY > box.bottom) dialog.close();
};
suggest.onclick = () => {
  idea.value = ideas[current].brief;
  idea.oninput();
  idea.focus();
};
idea.oninput = () => {
  idea.setCustomValidity("");
  suggest.hidden = Boolean(idea.value.trim());
};
form.onsubmit = event => {
  event.preventDefault();
  if (!idea.value.trim()) {
    idea.setCustomValidity("Describe what you want to make.");
    idea.reportValidity();
    return;
  }
  const budget = document.querySelector("#budget").value.trim() || "Still deciding";
  const tools = document.querySelector("#tools").value.trim() || "Still deciding";
  const sections = [["My idea", idea.value.trim()], ["Budget", budget], ["Tools I have", tools]];
  document.querySelector("#brief").textContent = sections.map(pair => pair.join("\n")).join("\n\n");
  const forAgent = ["For my AI agent", "Open a clone of https://github.com/SakethGG/Blueprint and follow AGENTS.md. " +
    "Start a project from the idea above, use my budget and tools at intake, and ask me before every decision that is mine."];
  const markdown = [...sections, forAgent].map(([heading, text]) => `## ${heading}\n\n${text}\n`).join("\n");
  const file = new Blob(["# Blueprint project brief\n\n", markdown], {type:"text/markdown"});
  download.href = URL.createObjectURL(file);
  showReview(true);
};
function clearDownload() {
  URL.revokeObjectURL(download.href);
  download.removeAttribute("href");
}
document.querySelector("#edit").onclick = () => {
  clearDownload();
  showReview(false);
};
dialog.onclose = clearDownload;
