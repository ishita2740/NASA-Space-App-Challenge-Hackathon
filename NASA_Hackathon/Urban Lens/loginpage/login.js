    let button = document.getElementById("button");

    button.addEventListener("click",(event)=>{
        event.preventDefault();
        console.log("clicked");
        window.location.href = "../homepage/home.html";
        
    });
    
function login(){
    let name = document.getElementById("name").value.trim();
    let email = document.getElementById("email").value.trim();

    if(!name && email){
        name = email.split("@")[0];
    }
    if(name){
        localStorage.setItem("name",name);
    }
    
    window.location.href= "../homepage/home.html";
}

