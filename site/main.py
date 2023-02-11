from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from fastapi.encoders import jsonable_encoder

import json
from owlready2 import  World

import urllib.parse
from collections import defaultdict


from typing import List
import re

# ------- Load & Auxiliary Functions ------- #

# Getting the prod version of the ontology ready
#switch later to gitlab main .owl
w = World()
onto = w.get_ontology("https://gitlab.com/ekolosok/atala-ontology/-/raw/dev/ontology.owl").load() 
base = "http://www.semanticweb.org/ekolosok/ontologies/2022/2/atala-ontology" #prefix for queries


# ------- Naming ------#
#should probably be put into a separate config file generated automatically based on the current .owl 
config = {
    "task": {
        "tool_object_property_name": "fait_la_tâche", 
        "label_data_property_name": "nom_de_la_tâche"},
    "taskType": {
        "tool_object_property_name": "fait_la_tâche", 
        "label_data_property_name": "type_général_de_tâche_effectuée"},
    "language": {
        "tool_object_property_name": "est_prévu_pour_la_langue", 
        "label_data_property_name": "nom_de_la_langue"},
}

### 'add resource' functions

def format_name(text : str):
    return text[0].upper() + text[1:].replace('_', ' ')

def get_github_link(s, resource_name, ):
    encoded_file = urllib.parse.quote(s.encode('utf8'))
    filename = str(resource_name) + ".json"
    github_link = "https://github.com/santiagohy/test/new/dev/resources/new?value=" + encoded_file + "&filename=" + filename
    return github_link

# Getting data

tasks = [y for x in onto['tâche'].instances() for y in x.nom_de_la_tâche]
task_types = list(set(value for x in onto['tâche'].instances() for value in onto['type_général_de_tâche_effectuée'][x]))

resources = []
for x in onto['ressource'].subclasses():
    if list(x.subclasses()):  #and if the child classes have children?      
        for y in x.subclasses():
            resources.append(format_name(y.name))
    else:
        resources.append(format_name(x.name))
resources.append("Autre type de ressource")

tools = [y.name for x in onto.ressource.subclasses() for y in x.subclasses() if x == onto.outil]
tool_idvs = [y.name for x in onto.ressource.subclasses() for y in x.instances() if x == onto.outil]
algo_idvs = [y.name for x in onto.ressource.subclasses() for y in x.instances() if x == onto.algorithme]

linguistic_resources = [y.name for x in onto.ressource.subclasses() for y in x.subclasses() if x == onto.ressource_linguistique]
languages = [y for x in onto['langue'].instances() for y in x.nom_de_la_langue]
licenses = [y for x in onto['licence'].instances() for y in x.nom_de_la_licence]
programming_languages = [y for x in onto['langage_de_programmation'].instances() for y in x.nom_du_langage_de_programmation]
os_distributions = [y for x in onto['OS'].instances() for y in x.nom_de_os]

### 'explore' functions

def prefix(x: str):
    #add prefix to anything except variable, a(?), rdf:type
    if x[0] == '<': #already has prefix
        return x
    if x[0] == "'": #is a string
        return x
    if x[:4] == 'rdf:': #standard things like rdf:type, no prefix needed
        return x
    if x[0] == '?': #variables, no prefix needed
        return x
    return f"<{base}#{x}>"

class ConditionTriplet:
    def __init__(self, arg, operator, value):
        self.arg = arg
        self.operator = operator
        self.value = value

    def verify(self):
        #TODO: verify that condition uses object properties from ontology or is otherwise valid 
        return True

    def spell(self):
        return f"{prefix(self.arg)} {prefix(self.operator)} {prefix(self.value)} ."
        
class ConditionTripletNode:
    def __init__(self, operator, leaves):
        self.operator = operator.lower()
        self.leaves = leaves

    def verify(self):
        return True

    def spell(self):
        if (self.operator == 'and'):
            return '\n'.join([leave.spell() for leave in self.leaves])
        elif (self.operator == 'or'):
            return '\nUNION'.join([f"{{ {leave.spell()} }}" for leave in self.leaves])

class SPARQLQuery:
    def __init__(self, 
                args, 
                conditions, #('and', ('or', Condition, Condition, Condition), Condition)
                filters=[],
                action=""): 
                #TODO: add type annotation with pydentic
                #TODO: add filter parsing and writing
        self.args = args
        self.conditions = conditions
        self.filters = filters
        self.action = action

    def verify(self):
        #TODO
        return True

    def spell(self):
        args = ' '.join(self.args)
        if self.filters:
            filters = '&& '.join(self.filters)
            filter_sub_expression = f'filter {filters}'
        else:
            filter_sub_expression = ''
        if self.conditions:
            conditions = '\n'.join([condition.spell() for condition in self.conditions])
            where_sub_expression = f'where {{ {conditions} {filter_sub_expression} }}'
        else:
            where_sub_expression = ''
        action_sub_expression = str(self.action)
        return f"select {args} {where_sub_expression} {action_sub_expression}"

def construct_tool_query_from_filters(filters: List[dict]):
    conditions = []
    type_triplet = ConditionTriplet(arg='?tool', operator='rdf:type', value='ressource')
    for idx, f in enumerate(filters): 
        #f: {"task": ["Task1", "Task3"]}
        f_type = list(f.keys())[0]
        f_values = list(f.values())[0]
        f_name = 'f%d' % idx

        relevant_config = config[f_type]

        op_operator = relevant_config["tool_object_property_name"]
        name_operator = relevant_config["label_data_property_name"]

        print ("_______________________________")
        print ("_______________________________")
        init_triplet = ConditionTriplet(arg='?tool', operator=op_operator, value=f'?{f_name}')
        value_triplets = []
        for value in f_values:
            value_triplet = ConditionTriplet(arg=f'?{f_name}', operator=name_operator, value=f"'{value}'")
            value_triplets.append(value_triplet)
        OR_for_labels_of_f = ConditionTripletNode('OR', value_triplets)
        node_for_filter_f = ConditionTripletNode('AND', [init_triplet, OR_for_labels_of_f])
        conditions.append(node_for_filter_f)

    query = SPARQLQuery(args=['?tool'], conditions=conditions, filters=[], action='')
    return query

def merge_query_and_filters(query, filters):
    print ("Merging query and filters is not supported in this version")
    return query

def add_prefix_to_query(query):
    #TO re-DO: parse query, verify, reconstruct with prefix
    #this won't work for more complicated queries like 
    '''
    SELECT DISTINCT ?label ?process
    WHERE {
      { ?process obo:part_of go:GO_0007165 } # integral to
          UNION
      { ?process rdfs:subClassOf go:GO_0007165 } # refinement of
      ?process rdfs:label ?label
    } FILTER(?g1 != ?g2 && ?g1 != ?g3 && ?g2 != ?g3) .
    '''
    query = query.strip().strip('\n')

    if not query:
        return ""
    print ("query: " + query)
    select_x_where, conditions = query.strip('}').split('{')
    x_name = select_x_where.split()[1]
    valid_query = select_x_where + '{\n'
        
    for condition in conditions.split('.'):
        valid_condition = ''
        for x in condition.split():
            x = x.strip().strip('\n')
            if x[0] != '?' and x[0] != '<' and x not in ['a', 'rdf:type']:
                x = "<%s#%s>" % (base, x.strip().strip('\n'))
            valid_condition += x + ' '
        valid_condition += '.\n' 
        valid_query += valid_condition
    
    valid_query += '}'
    return valid_query

def remove_prefix(query):
   # return ' '.join(t.removeprefix(f'<{base}#').removesuffix('>') for t in query.split()) #works for Python 3.9 +
    tokens = query.split()
    for idx in range(len(tokens)):
        if tokens[idx].startswith("<"+base):
            tokens[idx] = re.sub(base+'#', '', tokens[idx])
            tokens[idx] = re.sub('<', '', tokens[idx])
            tokens[idx] = re.sub('>', '', tokens[idx])
    return ' '.join(tokens)

def get_tool_info(tool):
    return {"name": [x for x in tool.nom_de_la_ressource],
            "class": [str(x).split('.')[-1] for x in tool.is_a],
            "description": {
                "license": [x.nom_de_la_licence[0] for x in tool.a_pour_licence],
                "details": [x for x in tool.description_de_la_ressource],
                "links": [x for x in tool.site_de_la_ressource]
            }}

def get_tools(query, filter_dict, options=None):
    tools = []

    #remove filters with empty lists
    filters = []
    for key, value in filter_dict.items():
        if value:
            filters.append({key: value})
    print (filters) #[{"task": ["Task1", "Task2"]}, {"langauge": ["Lang1"]]

    if not options: #set default option values
        options = {"merge_query_and_filters": False, "update_query": True}

    if (options["merge_query_and_filters"] and bool(filters)):
        query = merge_query_and_filters(query, filters)
    elif (bool(filters) and not options["merge_query_and_filters"]):
        #create empty query from filters
        queryObject = construct_tool_query_from_filters(filters)
        query = queryObject.spell()
        print ("This query was constructed from filters:")
        print (query)
    elif (not filters):
        query = add_prefix_to_query(query) #somehow validates a query, adds the base url

    tools_onto = list(w.sparql(query))
    for x in tools_onto:
        tools.append(get_tool_info(x[0]))

    query = remove_prefix(query)
    return query, tools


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
    query_exmpl = 'select ?tool where {?tool est_utilisé_dans_le_langage python_3}'
    filter_dict_exmpl = {}
    _, tools = get_tools(query_exmpl, filter_dict_exmpl)
    return templates.TemplateResponse(
        "explore.html", {"request": request, "resources": resources, 
                         "tasks" : tasks, "task_types" : task_types, 
                         "languages" : languages, "licenses" : licenses,
                         "programming_languages" : programming_languages,
                         "os_distributions" : os_distributions,
                         "tools": tools, "query": query_exmpl, "filters":{}})

@app.get("/form", response_class=HTMLResponse)
async def read_item(request: Request):
    return templates.TemplateResponse(
        "form.html.jinja", {"request": request, "resources": resources, 
                            "tasks" : tasks, "task_types" : task_types,
                            "languages" : languages, "licenses" : licenses,
                            "programming_languages" : programming_languages, "os_distributions" : os_distributions
                            })

@app.get("/form-2", response_class=HTMLResponse)
async def read_item(request: Request):
    data = app.state.form1_response
    form2_display = app.state.form2_display
    return templates.TemplateResponse(
        "form-2.html.jinja", {"request": request, "data" : data, "resources" : resources, "form2_display" : form2_display, "tool_idvs" : tool_idvs, 
                                "tasks" : tasks, "tools" : tools, "algo_idvs" : algo_idvs})

@app.get("/download", response_class=HTMLResponse) #what is this one for?
async def read_item(request: Request):
    return templates.TemplateResponse(
        "download.html", {"request": request})

@app.get("/about-atala", response_class=HTMLResponse)
async def read_item(request: Request):
    return templates.TemplateResponse(
        "about-atala.html", {"request": request})


# ------- POST methods ------- #

@app.post("/res", response_class=HTMLResponse)
async def read_message(request: Request):
    # Retrieve form responses
    form1_response = defaultdict(list)
    res = await request.form()
    {form1_response[k].append(v) for k, v in res.multi_items() if v}

    # the next form depends on the option selected
    if any(t in form1_response["resource_type"] for t in tools) and "Algorithme" not in form1_response["resource_type"]:
        form2_display = "resource"
    elif any(t in form1_response["resource_type"] for t in tools) and "Algorithme" in form1_response["resource_type"]:
        form2_display = "both"
    elif any(t not in form1_response["resource_type"] for t in tools) and "Algorithme" in form1_response["resource_type"]:
        form2_display = "algorithm"
    else:
        form2_display = "none"

    app.state.form2_display = form2_display
    
    # Stock form responses into the app object
    app.state.form1_response = dict(form1_response)
    # Json to use as issue in GitHub
    jsn = json.dumps(form1_response, indent=4, ensure_ascii=False)
    github_link = get_github_link(jsn, form1_response["resource_name"])
    return templates.TemplateResponse(  
        "res.html.jinja", {"request": request, "data" : form1_response, "linguistic_resources": linguistic_resources, "github_link": github_link})

@app.post("/res-2", response_class=HTMLResponse)
async def read_message(request: Request):
    # Retrieve form responses
    form2_response = defaultdict(list)
    res = await request.form()
    {form2_response[k].append(v) for k, v in res.multi_items() if v}

    # Stock form responses into the app object
    # jsn_form2 = json.dumps(form2_response, indent=4, ensure_ascii=False)
    form1_response = app.state.form1_response
    # Json to use as issue in GitHub
    jsn_form1 = json.dumps(form1_response, indent=4, ensure_ascii=False)
    github_link = get_github_link(jsn_form1, form1_response["resource_name"])
    return templates.TemplateResponse(  
        "res-2.html.jinja", {"request": request, "data" : form1_response, "data2" : form2_response, 
                            "linguistic_resources": linguistic_resources, "github_link": github_link})

@app.post("/explore", response_class=HTMLResponse)
async def process_explore_sparql_filters_query(request: Request):
    # res = await request.form()
    # res = request.data()
    # data = jsonable_encoder(res)
    data = await request.json()
    sparql_query = data["sparql_query"].strip().strip('\n')
    filter_dict = data["filters"] #list of dictionaries with structure: {"task": ["Task1", "Task2"], }
    if not filter_dict:
        filter_dict = {}
    options = data["options"] #user settings
    if not options:
        options = []
    # filters = data.filters_resource_types #add other filters
   # sparql_query_upd = update_sparql_query_with_filters(sparql_query, filters)
    processed_query, tools = get_tools(sparql_query, filter_dict, options)
    return templates.TemplateResponse(
        "explore.html", {"request": request, "resources": resources, 
                         "tasks" : tasks, "task_types" : task_types, 
                         "languages" : languages, "licenses" : licenses,
                         "programming_languages" : programming_languages,
                         "os_distributions" : os_distributions,
                         "tools": tools, "query": processed_query, "filters": filter_dict})

