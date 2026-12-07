// Native MathML keeps the downloaded guide readable without scripts or web fonts.
const LabMath = {
  render(element, latex) {
    katex.render(latex, element, {
      output: "mathml",
      displayMode: element.classList.contains("display-math"),
      throwOnError: true,
    });
    return element;
  },

  typeset(root) {
    for (const element of root.querySelectorAll(".tex")) {
      if (!element.querySelector("math")) this.render(element, element.textContent.trim());
    }
  },

  inline(latex) {
    return this.render(document.createElement("span"), latex);
  },
};

document.addEventListener("DOMContentLoaded", () => LabMath.typeset(document));
