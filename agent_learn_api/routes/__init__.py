from agent_learn_api.routes.auth import auth_bp
from agent_learn_api.routes.learn import learn_bp
from agent_learn_api.routes.workspace import workspace_bp

blueprints = [auth_bp, workspace_bp, learn_bp]
