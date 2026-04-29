from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import Schedule, Case, User
from routes import ScheduleForm
from datetime import datetime, date, timedelta
from sqlalchemy import or_

schedule = Blueprint('schedule', __name__)

def init_form_choices(form):
    cases = Case.query.all()
    form.case_id.choices = [(0, '无关联案件')] + [(c.id, f'{c.case_number} - {c.title}') for c in cases]
    
    lawyers = User.query.filter_by(role='lawyer').all()
    form.lawyer_id.choices = [(0, '请选择律师')] + [(l.id, l.name or l.username) for l in lawyers]

@schedule.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search = request.args.get('search', '')
    status = request.args.get('status', '')
    schedule_type = request.args.get('schedule_type', '')
    date_filter = request.args.get('date_filter', '')
    
    query = Schedule.query
    
    if search:
        query = query.filter(or_(
            Schedule.title.contains(search),
            Schedule.location.contains(search),
            Schedule.judge.contains(search)
        ))
    
    if status:
        query = query.filter_by(status=status)
    
    if schedule_type:
        query = query.filter_by(schedule_type=schedule_type)
    
    today = date.today()
    if date_filter == 'today':
        query = query.filter(Schedule.schedule_date == today)
    elif date_filter == 'this_week':
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        query = query.filter(Schedule.schedule_date.between(week_start, week_end))
    elif date_filter == 'this_month':
        month_start = today.replace(day=1)
        if today.month == 12:
            month_end = today.replace(year=today.year+1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = today.replace(month=today.month+1, day=1) - timedelta(days=1)
        query = query.filter(Schedule.schedule_date.between(month_start, month_end))
    
    pagination = query.order_by(Schedule.schedule_date.desc(), Schedule.start_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    schedules = pagination.items
    
    type_labels = {
        'hearing': '开庭',
        'meeting': '会议',
        'consultation': '咨询',
        'deadline': '截止日期',
        'other': '其他'
    }
    
    status_labels = {
        'pending': '待处理',
        'in_progress': '进行中',
        'completed': '已完成',
        'cancelled': '已取消'
    }
    
    priority_labels = {
        'low': '低',
        'normal': '正常',
        'high': '高',
        'urgent': '紧急'
    }
    
    return render_template(
        'schedule/list.html',
        title='日程管理',
        schedules=schedules,
        pagination=pagination,
        type_labels=type_labels,
        status_labels=status_labels,
        priority_labels=priority_labels,
        search=search,
        status=status,
        schedule_type=schedule_type,
        date_filter=date_filter,
        today=today
    )

@schedule.route('/calendar')
@login_required
def calendar():
    return render_template('schedule/calendar.html', title='日程日历')

@schedule.route('/api/calendar_events')
@login_required
def calendar_events():
    start = request.args.get('start', '')
    end = request.args.get('end', '')
    
    query = Schedule.query.filter(Schedule.status != 'cancelled')
    
    if start and end:
        try:
            start_date = datetime.strptime(start[:10], '%Y-%m-%d').date()
            end_date = datetime.strptime(end[:10], '%Y-%m-%d').date()
            query = query.filter(Schedule.schedule_date.between(start_date, end_date))
        except:
            pass
    
    schedules = query.all()
    
    type_colors = {
        'hearing': '#dc3545',
        'meeting': '#007bff',
        'consultation': '#28a745',
        'deadline': '#ffc107',
        'other': '#6c757d'
    }
    
    events = []
    for s in schedules:
        start_datetime = datetime.combine(s.schedule_date, s.start_time) if s.start_time else datetime.combine(s.schedule_date, datetime.min.time())
        end_datetime = datetime.combine(s.schedule_date, s.end_time) if s.end_time else start_datetime + timedelta(hours=1)
        
        events.append({
            'id': s.id,
            'title': s.title,
            'start': start_datetime.isoformat(),
            'end': end_datetime.isoformat(),
            'color': type_colors.get(s.schedule_type, '#6c757d'),
            'url': url_for('schedule.view', id=s.id)
        })
    
    return jsonify(events)

@schedule.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    form = ScheduleForm()
    init_form_choices(form)
    
    if form.validate_on_submit():
        schedule_obj = Schedule(
            title=form.title.data,
            schedule_type=form.schedule_type.data,
            case_id=form.case_id.data if form.case_id.data > 0 else None,
            lawyer_id=form.lawyer_id.data if form.lawyer_id.data > 0 else None,
            schedule_date=form.schedule_date.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data,
            location=form.location.data,
            court_room=form.court_room.data,
            judge=form.judge.data,
            priority=form.priority.data,
            status=form.status.data,
            reminder_days_before=form.reminder_days_before.data,
            description=form.description.data,
            notes=form.notes.data
        )
        
        try:
            db.session.add(schedule_obj)
            db.session.commit()
            flash('日程创建成功！', 'success')
            return redirect(url_for('schedule.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'创建日程失败: {str(e)}', 'danger')
    
    return render_template('schedule/create.html', form=form, title='新增日程')

@schedule.route('/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    schedule_obj = Schedule.query.get_or_404(id)
    form = ScheduleForm(obj=schedule_obj)
    init_form_choices(form)
    
    if form.validate_on_submit():
        schedule_obj.title = form.title.data
        schedule_obj.schedule_type = form.schedule_type.data
        schedule_obj.case_id = form.case_id.data if form.case_id.data > 0 else None
        schedule_obj.lawyer_id = form.lawyer_id.data if form.lawyer_id.data > 0 else None
        schedule_obj.schedule_date = form.schedule_date.data
        schedule_obj.start_time = form.start_time.data
        schedule_obj.end_time = form.end_time.data
        schedule_obj.location = form.location.data
        schedule_obj.court_room = form.court_room.data
        schedule_obj.judge = form.judge.data
        schedule_obj.priority = form.priority.data
        schedule_obj.status = form.status.data
        schedule_obj.reminder_days_before = form.reminder_days_before.data
        schedule_obj.description = form.description.data
        schedule_obj.notes = form.notes.data
        
        try:
            db.session.commit()
            flash('日程更新成功！', 'success')
            return redirect(url_for('schedule.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'更新日程失败: {str(e)}', 'danger')
    
    if request.method == 'GET':
        form.case_id.data = schedule_obj.case_id or 0
        form.lawyer_id.data = schedule_obj.lawyer_id or 0
    
    return render_template('schedule/edit.html', form=form, schedule=schedule_obj, title='编辑日程')

@schedule.route('/<int:id>/view')
@login_required
def view(id):
    schedule_obj = Schedule.query.get_or_404(id)
    
    type_labels = {
        'hearing': '开庭',
        'meeting': '会议',
        'consultation': '咨询',
        'deadline': '截止日期',
        'other': '其他'
    }
    
    status_labels = {
        'pending': '待处理',
        'in_progress': '进行中',
        'completed': '已完成',
        'cancelled': '已取消'
    }
    
    priority_labels = {
        'low': '低',
        'normal': '正常',
        'high': '高',
        'urgent': '紧急'
    }
    
    return render_template(
        'schedule/view.html',
        title='日程详情',
        schedule=schedule_obj,
        type_labels=type_labels,
        status_labels=status_labels,
        priority_labels=priority_labels
    )

@schedule.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('schedule.list'))
    
    schedule_obj = Schedule.query.get_or_404(id)
    
    try:
        db.session.delete(schedule_obj)
        db.session.commit()
        flash('日程删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除日程失败: {str(e)}', 'danger')
    
    return redirect(url_for('schedule.list'))
