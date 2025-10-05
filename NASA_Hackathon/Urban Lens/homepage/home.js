document.getElementById("submitBtn").addEventListener("click", function () {
  const country = document.getElementById("country").value;
  const city = document.getElementById("city").value;
  const issue = document.getElementById("issue").value;

  if (!country || !city || !issue) {
    alert("⚠️ Please select all options before submitting.");
    return;
  }

  // ✅ Check the special case: India + Chandigarh + Green
  if (country === "India" && city === "Chandigarh" && issue === "Green") {
    window.location.href = "../issues/chandigarh_green_dynamic.html"; // redirect to the page
  } else {
    alert(`(No page found for this combination)\nChoose Country : India\nCity : Chandigarh\nIssue : Green Cover & Land used`);
  }
});
