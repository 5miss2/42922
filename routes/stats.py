from flask import Blueprint, render_template, jsonify
from flask_login import login_required
from extensions import db
from models import Case, Client, Fee, Schedule, Contract
from datetime import datetime, date, timedelta
from sqlalchemy import func, extract

stats = Blueprint('stats', __name__)

@stats.route('/')
@login_required
def index():
    today = date.today()
    start_of_year = date(today.year, 1, 1)
    start_of_month = date(today.year, today.month, 1)
    
    total_cases = Case.query.count()
    active_cases = Case.query.filter(Case.status.in_(['pending', 'processing', 'appeal'])).count()
    closed_cases = Case.query.filter_by(status='closed').count()
    
    total_clients = Client.query.count()
    
    total_fees = db.session.query(func.sum(Fee.total_amount)).scalar() or 0
    received_fees = db.session.query(func.sum(Fee.paid_amount)).scalar() or 0
    pending_fees = total_fees - received_fees
    
    today_schedules = Schedule.query.filter(
        Schedule.schedule_date == today,
        Schedule.status != 'cancelled'
    ).count()
    
    upcoming_week = today + timedelta(days=7)
    upcoming_schedules = Schedule.query.filter(
        Schedule.schedule_date > today,
        Schedule.schedule_date <= upcoming_week,
        Schedule.status != 'cancelled'
    ).count()
    
    this_month_cases = Case.query.filter(
        Case.created_at >= datetime.combine(start_of_month, datetime.min.time())
    ).count()
    
    this_year_cases = Case.query.filter(
        Case.created_at >= datetime.combine(start_of_year, datetime.min.time())
    ).count()
    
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
        'stats/index.html',
        title='统计分析',
        total_cases=total_cases,
        active_cases=active_cases,
        closed_cases=closed_cases,
        total_clients=total_clients,
        total_fees=total_fees,
        received_fees=received_fees,
        pending_fees=pending_fees,
        today_schedules=today_schedules,
        upcoming_schedules=upcoming_schedules,
        this_month_cases=this_month_cases,
        this_year_cases=this_year_cases,
        status_labels=status_labels,
        type_labels=type_labels
    )

@stats.route('/api/case_status')
@login_required
def case_status():
    result = db.session.query(
        Case.status, func.count(Case.id)
    ).group_by(Case.status).all()
    
    labels = {
        'pending': '待处理',
        'processing': '处理中',
        'closed': '已结案',
        'suspended': '暂停',
        'appeal': '上诉中'
    }
    
    data = []
    for status, count in result:
        data.append({
            'label': labels.get(status, status),
            'value': count
        })
    
    return jsonify(data)

@stats.route('/api/case_type')
@login_required
def case_type():
    result = db.session.query(
        Case.case_type, func.count(Case.id)
    ).group_by(Case.case_type).all()
    
    labels = {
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
    
    data = []
    for case_type, count in result:
        data.append({
            'label': labels.get(case_type, case_type),
            'value': count
        })
    
    return jsonify(data)

@stats.route('/api/monthly_cases')
@login_required
def monthly_cases():
    today = date.today()
    months_data = []
    
    for i in range(11, -1, -1):
        month = today - timedelta(days=i*30)
        start_of_month = date(month.year, month.month, 1)
        if month.month == 12:
            end_of_month = date(month.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_of_month = date(month.year, month.month + 1, 1) - timedelta(days=1)
        
        count = Case.query.filter(
            Case.created_at >= datetime.combine(start_of_month, datetime.min.time()),
            Case.created_at <= datetime.combine(end_of_month, datetime.max.time())
        ).count()
        
        months_data.append({
            'month': start_of_month.strftime('%Y-%m'),
            'count': count
        })
    
    return jsonify(months_data)

@stats.route('/api/fee_stats')
@login_required
def fee_stats():
    total_fees = db.session.query(func.sum(Fee.total_amount)).scalar() or 0
    received_fees = db.session.query(func.sum(Fee.paid_amount)).scalar() or 0
    pending_fees = total_fees - received_fees
    
    status_result = db.session.query(
        Fee.status, func.sum(Fee.total_amount)
    ).group_by(Fee.status).all()
    
    status_labels = {
        'pending': '待收款',
        'partial': '部分收款',
        'paid': '已收款',
        'overdue': '逾期'
    }
    
    status_data = []
    for status, amount in status_result:
        status_data.append({
            'label': status_labels.get(status, status),
            'value': float(amount or 0)
        })
    
    return jsonify({
        'total': float(total_fees),
        'received': float(received_fees),
        'pending': float(pending_fees),
        'status_data': status_data
    })

@stats.route('/api/schedule_type')
@login_required
def schedule_type():
    result = db.session.query(
        Schedule.schedule_type, func.count(Schedule.id)
    ).filter(
        Schedule.status != 'cancelled'
    ).group_by(Schedule.schedule_type).all()
    
    labels = {
        'hearing': '开庭',
        'meeting': '会议',
        'consultation': '咨询',
        'deadline': '截止日期',
        'other': '其他'
    }
    
    data = []
    for schedule_type, count in result:
        data.append({
            'label': labels.get(schedule_type, schedule_type),
            'value': count
        })
    
    return jsonify(data)
