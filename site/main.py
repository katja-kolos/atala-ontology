from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from fastapi.encoders import jsonable_encoder

import json
from owlready2 import get_ontology, World

import urllib.parse

# ------- Load & Auxiliary Functions ------- #

# Getting the prod version of the ontology ready
w = World()
onto = w.get_ontology("https://gitlab.com/ekolosok/atala-ontology/-/raw/main/ontology.owl").load() #notre gitlab main .owl


### 'add resource' functions

def format_name(text : str):
    return text[0].upper() + text[1:].replace('_', ' ')

def get_github_link(s, resource_name, ):
    encoded_file = urllib.parse.quote(s.encode('utf8'))
    filename = resource_name + ".json"
    github_link = "https://github.com/santiagohy/test/new/dev/resources/new?value=" + encoded_file + "&filename=" + filename
    return github_link

# Getting data
tasks = [format_name(y) for x in onto['tâche'].instances() for y in x.nom_tâche] + ["Autre"] #format_name(y)?
task_types = list(set(value for x in onto['tâche'].instances() for value in onto['type_général_de_tâche'][x])) + ["Autre"]

resources = []
for x in onto['ressource'].subclasses():
    if list(x.subclasses()):  #and if the child classes have children?      
        for y in x.subclasses():
            resources.append(format_name(y.name))
    else:
        resources.append(format_name(x.name))
resources.append("Autre")
languages = [format_name(y) for x in onto['langue'].instances() for y in x.nom_langue] + ["Autre"]
licenses = [format_name(y) for x in onto['licence'].instances() for y in x.nom_licence]
programming_language = [format_name(y) for x in onto['langage_de_programmation'].instances() for y in x.nom_langage_de_programmation] + ["Autre"]
os_distributions = [format_name(y) for x in onto['OS'].instances() for y in x.nom_OS_distributon] + ["Autre"]


### 'explore' functions

def parse_query(query, filters, base="http://www.semanticweb.org/ekolosok/ontologies/2022/2/atala-ontology"):
    select_x_where, conditions = query.strip().strip('}').split('{')
    x_name = select_x_where.split()[1]
    valid_query = select_x_where + '{\n'
    if filters:
        filter_query = 'VALUES ?type99 {' + " ".join([("<%s#%s>" % (base,x)) for x in filters.keys() if filters[x]]) + "}\n"
        valid_query += filter_query
        valid_query += "%s rdf:type ?type99 .\n" % x_name
        
    for condition in conditions.split('.'):
        valid_condition = ''
        for x in condition.split():
            if x.strip().strip('\n')[0] != '?' and x not in ['a', 'rdf:type']:
                x = "<%s#%s>" % (base, x.strip().strip('\n'))
            valid_condition += x + ' '
        valid_condition += '.\n' 
        valid_query += valid_condition
    
    valid_query += '}'
    print (valid_query)
    return valid_query

def get_tool_info(tool):
    return {"name": [x for x in tool.nom_ressource],
            "class": [str(x).split('.')[-1] for x in tool.is_a],
            "description": {
                "license": [x.nom_licence[0] for x in tool.a_licence],
                "details": [x for x in tool.description_ressource],
                "links": [x for x in tool.site_ressource]
            }}

def get_tools(query, filters):
    tools = []
    query = parse_query(query, filters)
    tools_onto = list(w.sparql(query))
    for x in tools_onto:
        tools.append(get_tool_info(x[0]))
    return tools


# ------- Mounting App ------- #

app = FastAPI()

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


# ------- GET methods ------- #

@app.get("/index", response_class=HTMLResponse) #maybe the route could be called home?
async def read_item(request: Request):
    return templates.TemplateResponse(
        "index.html", {"request": request})

@app.get("/explore", response_class=HTMLResponse) #kk
async def read_item(request: Request):
    queryexmpl = 'select ?tool where {?tool utilisé_dans_le_langage Python_3}'
    filtersexmpl = []
    tools = get_tools(queryexmpl, filtersexmpl)
    return templates.TemplateResponse(
        "explore.html", {"request": request, "resources": resources, 
                         "tasks" : tasks, "task_types" : task_types, 
                         "tools": tools, "query": queryexmpl})

@app.get("/form", response_class=HTMLResponse)
async def read_item(request: Request):
    return templates.TemplateResponse(
        "form.html.jinja", {"request": request, "resources": resources, 
                            "tasks" : tasks, "task_types" : task_types,
                            "languages" : languages, "licenses" : licenses,
                            "programming_language" : programming_language, "os_distributions" : os_distributions
                            })

@app.get("/form-1", response_class=HTMLResponse) #what is this one for?
async def read_item(request: Request):
    return templates.TemplateResponse(
        "form.html.jinja", {"request": request})

@app.get("/download", response_class=HTMLResponse) #what is this one for?
async def read_item(request: Request):
    return templates.TemplateResponse(
        "download.html", {"request": request})

@app.get("/about-atala", response_class=HTMLResponse)
async def read_item(request: Request):
    return templates.TemplateResponse(
        "about-atala.html", {"request": request})


# ------- POST methods ------- #

@app.post("/form-1", response_class=HTMLResponse)
async def read_message(request: Request):
    res = await request.form()
    data = jsonable_encoder(res)
    jsn = json.dumps(data, indent=4, ensure_ascii=False)
    github_link = get_github_link(jsn, data["resource_name"])
    return templates.TemplateResponse(  
        "form-1.html.jinja", {"request": request, "data" : data, "github_link": github_link})

@app.post("/explore", response_class=HTMLResponse)
async def process_explore_query(request: Request):
    res = await request.form()
    data = jsonable_encoder(res)
    sparql_query = data["sparql_query"]
    # filters = data.filters_resource_types #add other filters
    tools = get_tools(sparql_query, filters=[])
    return templates.TemplateResponse(
        "explore.html", {"request": request, "resources": resources, 
                         "tasks" : tasks, "task_types" : task_types, 
                         "tools": tools, "query": sparql_query})