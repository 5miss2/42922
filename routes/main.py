from flask import Blueprint, render_template
from flask_login import login_required, current_user
from extensions import db
from models import Case, Client, Schedule, Fee
from datetime import datetime, date, timedelta
from sqlalchemy import func

main = Blueprint('main', __name__)

@main.route('/')
@main.route('/index')
@login_required
def index():
    today = date.today()
    week_end = today + timedelta(days=7)
    
    total_cases = Case.query.count()
    active_cases = Case.query.filter(Case.status.in_(['pending', 'processing', 'appeal'])).count()
    closed_cases = Case.query.filter_by(status='closed').count()
    
    total_clients = Client.query.count()
    
    today_schedules = Schedule.query.filter(
        Schedule.schedule_date == today,
        Schedule.status != 'cancelled'
    ).order_by(Schedule.start_time).all()
    
    upcoming_schedules = Schedule.query.filter(
        Schedule.schedule_date > today,
        Schedule.schedule_date <= week_end,
        Schedule.status != 'cancelled'
    ).order_by(Schedule.schedule_date, Schedule.start_time).all()
    
    pending_fees = Fee.query.filter(Fee.status.in_(['pending', 'partial', 'overdue'])).all()
    total_pending_amount = sum(f.balance for f in pending_fees) if pending_fees else 0
    
    recent_cases = Case.query.order_by(Case.created_at.desc()).limit(5).all()
    
    case_status_stats = db.session.query(
        Case.status, func.count(Case.id)
    ).group_by(Case.status).all()
    
    case_type_stats = db.session.query(
        Case.case_type, func.count(Case.id)
    ).group_by(Case.case_type).all()
    
    status_labels = {
        'pending': '待处理',
        'processing': '处理中',
        'closed': '已结案',
        'suspended': '暂停',
        'appeal': '上诉中'
    }
    
    type_labels = {
        'civil': '民事',
        'criminal': '刑事',
        'administrative': '行政',
        'commercial': '商事',
        'labor': '劳动',
        'intellectual': '知识产权',
        'family': '婚姻家庭',
        'inheritance': '继承',
        'other': '其他'
    }
    
    return render_template(
        'main/index.html',
        title='系统首页',
        total_cases=total_cases,
        active_cases=active_cases,
        closed_cases=closed_cases,
        total_clients=total_clients,
        today_schedules=today_schedules,
        upcoming_schedules=upcoming_schedules,
        pending_fees=pending_fees,
        total_pending_amount=total_pending_amount,
        recent_cases=recent_cases,
        case_status_stats=case_status_stats,
        case_type_stats=case_type_stats,
        status_labels=status_labels,
        type_labels=type_labels,
        today=today
    )
