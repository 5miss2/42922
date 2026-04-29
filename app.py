from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import login_user, login_required, logout_user, current_user
from config import config
from extensions import db, login_manager, migrate
from datetime import datetime
import os

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    basedir = os.path.abspath(os.path.dirname(__file__))
    
    instance_path = os.path.join(basedir, 'instance')
    if not os.path.exists(instance_path):
        os.makedirs(instance_path)
    
    uploads_path = os.path.join(basedir, 'uploads')
    if not os.path.exists(uploads_path):
        os.makedirs(uploads_path)
    
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录以访问此页面。'
    
    from models import User, Case, Client, Contract, Document, Fee, Schedule
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    from routes.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')
    
    from routes.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from routes.case import case as case_blueprint
    app.register_blueprint(case_blueprint, url_prefix='/case')
    
    from routes.client import client as client_blueprint
    app.register_blueprint(client_blueprint, url_prefix='/client')
    
    from routes.contract import contract as contract_blueprint
    app.register_blueprint(contract_blueprint, url_prefix='/contract')
    
    from routes.schedule import schedule as schedule_blueprint
    app.register_blueprint(schedule_blueprint, url_prefix='/schedule')
    
    from routes.document import document as document_blueprint
    app.register_blueprint(document_blueprint, url_prefix='/document')
    
    from routes.fee import fee as fee_blueprint
    app.register_blueprint(fee_blueprint, url_prefix='/fee')
    
    from routes.stats import stats as stats_blueprint
    app.register_blueprint(stats_blueprint, url_prefix='/stats')
    
    with app.app_context():
        db.create_all()
        
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@lawfirm.com',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
    
    return app

if __name__ == '__main__':
    app = create_app('development')
    
    instance_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance')
    if not os.path.exists(instance_path):
        os.makedirs(instance_path)
    
    uploads_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'uploads')
    if not os.path.exists(uploads_path):
        os.makedirs(uploads_path)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
