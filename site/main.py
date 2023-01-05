from fastapi import FastAPI, Form, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from pydantic.dataclasses import dataclass
from pydantic import BaseModel
from typing import List

import json
from owlready2 import get_ontology, World

import urllib.parse

### add resource functions

def format_name(text : str):
    return text[0].upper() + text[1:].replace('_', ' ')

def get_github_link(s, resource_name, ):
    encoded_file = urllib.parse.quote(s.encode('utf8'))
    filename = resource_name + ".json"
    github_link = "https://github.com/santiagohy/test/new/dev/resources/new?value=" + encoded_file + "&filename=" + filename
    return github_link

# Load ontology
onto = get_ontology("../ontology.owl").load()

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

### explore functions

# Getting the prod version of the ontology ready
w = World()
w.get_ontology("https://gitlab.com/ekolosok/atala-ontology/-/raw/main/ontology.owl").load() #notre gitlab main .owl
g = w.as_rdflib_graph()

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

@dataclass
class SimpleForm:
    name: str = Form()
    email: str = Form()
    personal_website: str = Form()
    resource_name: str = Form()
    resource_website: str = Form()
    resource_type: List[str] = Form()
    resource_description: str = Form()
    general_task: List[str] = Form()
    specific_task: List[str] = Form()
    task_description: str = Form()

@dataclass
class ExploreQuery:
    sparql_query: str = Form()

class ExploreQuery2(BaseModel):
    sparql_query: str
    # filters_task_types: list
    # filters_tasks: list
    # filters_resource_types: list
    #nlquery: str 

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
                            "tasks" : tasks, "task_types" : task_types})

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
async def read_message(request: Request, data: SimpleForm = Depends()): #Depends() --?
    dict_data = vars(data)
    del dict_data['__pydantic_initialised__'] #--?
    jsn = json.dumps(dict_data, indent=4, ensure_ascii=False)
    github_link = get_github_link(jsn, data.resource_name)
    return templates.TemplateResponse(  
        "form-1.html.jinja", {"request": request, "data": data, "github_link": github_link})

@app.post("/explore", response_class=HTMLResponse)
async def process_explore_query(request: Request, data: ExploreQuery = Depends()):
    print ("Explore POST request")
    dict_data = vars(data)
    del dict_data['__pydantic_initialised__']

    sparql_query = data.sparql_query
    # filters = data.filters_resource_types #add other filters

    tools = get_tools(sparql_query, filters=[])
    return templates.TemplateResponse(
        "explore.html", {"request": request, "resources": resources, 
                         "tasks" : tasks, "task_types" : task_types, 
                         "tools": tools, "query": sparql_query})



