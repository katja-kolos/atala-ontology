//config
const urlBase = "127.0.0.1:8000"; //localhost with default uvicorn port, modify if different

//global variables
let selectedTaskTypes = new Set([]);
let selectedTasks = new Set([]);
let selectedLanguages = new Set([]);


function hideFilterPane() {
    //make filter pane width minimal
    let inputPane = document.getElementById("explore-input");
    inputPane.style.width = "10%";
    //make results pane width occupy the rest of the space
    let resultsPane = document.getElementById("explore-results");
    resultsPane.style.width = "90%";
    //hide everything inside the filter pane
    // let filterContents = document.getElementById("filter-contents");
    // console.log(filterContents);
    // filterContents.style.display = "none";
    let filterLeftArrow = document.getElementById("filter-left-arrow");
    filterLeftArrow.style.display = "none";

    document.getElementById("click-and-select-query-interface").style.display = "none";
    // document.getElementById("filters-title").style.display = "none";
    // document.getElementById("filter-wrapper").style.display = "none";

    document.getElementById("sparql-query-interface").style.display = "none";
    // document.getElementById("query-title").style.display = "none";
    // document.getElementById("query-wrapper").style.display = "none";

    //display the right arrow
    let filterRightArrow = document.getElementById("filter-right-arrow");
    filterRightArrow.style.display = "block";
    // filterContents.childNodes[0].style.display = "block";
}

function showFilterPane() {
    //make filter pane width back to normal
    let inputPane = document.getElementById("explore-input");
    inputPane.style.width = "40%";
    //make results pane width occupy the rest of the space
    let resultsPane = document.getElementById("explore-results");
    resultsPane.style.width = "60%";
    //show everything inside the filter pane
    let filterLeftArrow = document.getElementById("filter-left-arrow");
    filterLeftArrow.style.display = "block";

    document.getElementById("click-and-select-query-interface").style.display = "block";
    // document.getElementById("filters-title").style.display = "block";
    // document.getElementById("filter-wrapper").style.display = "block";

    document.getElementById("sparql-query-interface").style.display = "block";
    // document.getElementById("query-title").style.display = "block";
    // document.getElementById("query-wrapper").style.display = "block";

    document.getElementById("filter-left-arrow").style.display = "block";

    //hide the left arrow
     document.getElementById("filter-right-arrow").style.display = "none";
}

function hideTasksPane() {
    let tasksPane = document.getElementById("filters-tasks-wrapper");
    tasksPane.style.display = "none";
    //hide the up arrow
    document.getElementById("filter-tasks-arrow-up").style.display = "none";
    //show the down arrow
    document.getElementById("filter-tasks-arrow-down").style.display = "block";
}

function showTasksPane() {
    let tasksPane = document.getElementById("filters-tasks-wrapper");
    tasksPane.style.display = "block";
    //show the up arrow
    document.getElementById("filter-tasks-arrow-up").style.display = "block";
    //hide the down arrow
    document.getElementById("filter-tasks-arrow-down").style.display = "none";
}

function updateTasksValue(value) {
    if (selectedTasks.has(value)) {
        //remove value
        selectedTasks.delete(value);
    } else {
        //add value
        selectedTasks.add(value);
    }
    console.log(selectedTasks);
}

function hideTaskTypesPane() {
    let taskTypesPane = document.getElementById("filters-taskTypes-wrapper");
    taskTypesPane.style.display = "none";
    //hide the up arrow
    document.getElementById("filter-taskTypes-arrow-up").style.display = "none";
    //show the down arrow
    document.getElementById("filter-taskTypes-arrow-down").style.display = "block";
}

function showTaskTypesPane() {
    let taskTypesPane = document.getElementById("filters-taskTypes-wrapper");
    taskTypesPane.style.display = "block";
    //show the up arrow
    document.getElementById("filter-taskTypes-arrow-up").style.display = "block";
    //hide the down arrow
    document.getElementById("filter-taskTypes-arrow-down").style.display = "none";
}

function updateTaskTypesValue(value) {
    if (selectedTaskTypes.has(value)) {
        //remove value
        selectedTaskTypes.delete(value);
    } else {
        //add value
        selectedTaskTypes.add(value);
    }
    console.log(selectedTaskTypes);
}

function post(location, data) {
    var xhr = new XMLHttpRequest();
    // xhr.open("POST", urlBase+'/'+location, async=true);
    xhr.open("POST", location, async=false);
    xhr.setRequestHeader('Content-Type', 'application/json');
    xhr.send(JSON.stringify(data));
    document.body.innerHTML = xhr.responseText;
    console.log("Sent");
    console.log(data);
}

function submitSPARQL() {
    let sparqlQuery = document.getElementById("sparql-query").value.trim();
    let response = post('explore', {
        "sparql_query": sparqlQuery,
        "filters": {},
        "options": [],
    });
}

function submitFilters() {
    //names to be used by main.py functions 
    post('explore', {
        "sparql_query": "",
        "filters": {
            "task": Array.from(selectedTasks),
            "taskType": Array.from(selectedTaskTypes), 
            "language": Array.from(selectedLanguages),
        },
        "options": [],
    });
}
