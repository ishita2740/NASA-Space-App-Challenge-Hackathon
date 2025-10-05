let button = document.getElementById("button");

    button.addEventListener("click",(event)=>{
        event.preventDefault();
        console.log("clicked");
        window.location.href = "../homepage/home.html";
        
    });

    function signup(){
        let email = document.getElementById("email").value.trim();

        let name = email ? email.split("@")[0] : "Guest";

        localStorage.setItem("name",name);

        window.location.href = "../homepage/home.html"
    }