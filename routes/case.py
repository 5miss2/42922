from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import Case, Client, User, Schedule, Document, Fee, Contract
from routes import CaseForm
from datetime import datetime, date
from sqlalchemy import or_

case = Blueprint('case', __name__)

def generate_case_number():
    today = date.today()
    year = today.year
    month = today.month
    
    prefix = f'AJ{year}{month:02d}'
    
    last_case = Case.query.filter(
        Case.case_number.like(f'{prefix}%')
    ).order_by(Case.case_number.desc()).first()
    
    if last_case:
        try:
            seq = int(last_case.case_number[-4:]) + 1
        except:
            seq = 1
    else:
        seq = 1
    
    return f'{prefix}{seq:04d}'

def init_form_choices(form):
    clients = Client.query.all()
    form.client_id.choices = [(0, '请选择客户')] + [(c.id, c.name) for c in clients]
    
    lawyers = User.query.filter_by(role='lawyer').all()
    form.assigned_lawyer_id.choices = [(0, '请选择律师')] + [(l.id, l.name or l.username) for l in lawyers]

@case.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search = request.args.get('search', '')
    status = request.args.get('status', '')
    case_type = request.args.get('case_type', '')
    assigned_lawyer_filter = request.args.get('assigned_lawyer', '', type=int)
    
    query = Case.query
    
    if not current_user.is_admin():
        query = query.filter(
            (Case.assigned_lawyer_id == current_user.id) | 
            (Case.assigned_lawyer_id == None)
        )
    
    if assigned_lawyer_filter and current_user.is_admin():
        query = query.filter_by(assigned_lawyer_id=assigned_lawyer_filter)
    
    if search:
        query = query.filter(or_(
            Case.title.contains(search),
            Case.case_number.contains(search),
            Case.court.contains(search)
        ))
    
    if status:
        query = query.filter_by(status=status)
    
    if case_type:
        query = query.filter_by(case_type=case_type)
    
    pagination = query.order_by(Case.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    cases = pagination.items
    
    lawyers = User.query.filter_by(role='lawyer').all()
    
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
    
    priority_labels = {
        'low': '低',
        'normal': '正常',
        'high': '高',
        'urgent': '紧急'
    }
    
    return render_template(
        'case/list.html',
        title='案件管理',
        cases=cases,
        pagination=pagination,
        status_labels=status_labels,
        type_labels=type_labels,
        priority_labels=priority_labels,
        search=search,
        status=status,
        case_type=case_type,
        lawyers=lawyers,
        assigned_lawyer_filter=assigned_lawyer_filter
    )

@case.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    form = CaseForm()
    init_form_choices(form)
    
    if request.method == 'GET':
        form.case_number.data = generate_case_number()
        form.status.data = 'pending'
        form.priority.data = 'normal'
    
    if form.validate_on_submit():
        existing_case = Case.query.filter_by(case_number=form.case_number.data).first()
        if existing_case:
            flash('案件编号已存在！', 'danger')
            return render_template('case/create.html', form=form, title='新增案件')
        
        case_obj = Case(
            case_number=form.case_number.data,
            title=form.title.data,
            case_type=form.case_type.data,
            status=form.status.data,
            priority=form.priority.data,
            client_id=form.client_id.data if form.client_id.data > 0 else None,
            assigned_lawyer_id=form.assigned_lawyer_id.data if form.assigned_lawyer_id.data > 0 else None,
            court=form.court.data,
            judge=form.judge.data,
            opposing_party=form.opposing_party.data,
            opposing_lawyer=form.opposing_lawyer.data,
            filing_date=form.filing_date.data,
            next_hearing_date=form.next_hearing_date.data,
            close_date=form.close_date.data,
            case_value=form.case_value.data,
            description=form.description.data,
            notes=form.notes.data
        )
        
        try:
            db.session.add(case_obj)
            db.session.commit()
            flash('案件创建成功！', 'success')
            return redirect(url_for('case.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'创建案件失败: {str(e)}', 'danger')
    
    return render_template('case/create.html', form=form, title='新增案件')

@case.route('/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    case_obj = Case.query.get_or_404(id)
    
    if not current_user.is_admin():
        if case_obj.assigned_lawyer_id and case_obj.assigned_lawyer_id != current_user.id:
            flash('您没有权限编辑此案件。', 'danger')
            return redirect(url_for('case.list'))
    
    form = CaseForm(obj=case_obj)
    init_form_choices(form)
    
    old_status = case_obj.status
    
    if form.validate_on_submit():
        if form.case_number.data != case_obj.case_number:
            existing_case = Case.query.filter_by(case_number=form.case_number.data).first()
            if existing_case:
                flash('案件编号已存在！', 'danger')
                return render_template('case/edit.html', form=form, case=case_obj, title='编辑案件')
        
        case_obj.case_number = form.case_number.data
        case_obj.title = form.title.data
        case_obj.case_type = form.case_type.data
        case_obj.status = form.status.data
        case_obj.priority = form.priority.data
        case_obj.client_id = form.client_id.data if form.client_id.data > 0 else None
        case_obj.assigned_lawyer_id = form.assigned_lawyer_id.data if form.assigned_lawyer_id.data > 0 else None
        case_obj.court = form.court.data
        case_obj.judge = form.judge.data
        case_obj.opposing_party = form.opposing_party.data
        case_obj.opposing_lawyer = form.opposing_lawyer.data
        case_obj.filing_date = form.filing_date.data
        case_obj.next_hearing_date = form.next_hearing_date.data
        case_obj.close_date = form.close_date.data
        case_obj.case_value = form.case_value.data
        case_obj.description = form.description.data
        case_obj.notes = form.notes.data
        
        if form.status.data == 'closed' and old_status != 'closed':
            if not case_obj.close_date:
                case_obj.close_date = date.today()
            flash('案件已标记为已结案。', 'success')
        elif form.status.data != 'closed' and old_status == 'closed':
            case_obj.close_date = None
            flash('案件已重新开启。', 'info')
        
        try:
            db.session.commit()
            flash('案件更新成功！', 'success')
            return redirect(url_for('case.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'更新案件失败: {str(e)}', 'danger')
    
    if request.method == 'GET':
        form.client_id.data = case_obj.client_id or 0
        form.assigned_lawyer_id.data = case_obj.assigned_lawyer_id or 0
    
    return render_template('case/edit.html', form=form, case=case_obj, title='编辑案件')

@case.route('/<int:id>/view')
@login_required
def view(id):
    case_obj = Case.query.get_or_404(id)
    
    if not current_user.is_admin():
        if case_obj.assigned_lawyer_id and case_obj.assigned_lawyer_id != current_user.id:
            flash('您没有权限查看此案件。', 'danger')
            return redirect(url_for('case.list'))
    
    schedules = Schedule.query.filter_by(case_id=id).order_by(Schedule.schedule_date.desc()).all()
    documents = Document.query.filter_by(case_id=id).order_by(Document.created_at.desc()).all()
    fees = Fee.query.filter_by(case_id=id).order_by(Fee.created_at.desc()).all()
    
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
    
    priority_labels = {
        'low': '低',
        'normal': '正常',
        'high': '高',
        'urgent': '紧急'
    }
    
    schedule_type_labels = {
        'hearing': '开庭',
        'meeting': '会议',
        'consultation': '咨询',
        'deadline': '截止日期',
        'other': '其他'
    }
    
    fee_type_labels = {
        'agency_fee': '代理费',
        'legal_advisor_fee': '法律顾问费',
        'consulting_fee': '咨询费',
        'travel_expense': '差旅费',
        'court_fee': '诉讼费',
        'other': '其他'
    }
    
    fee_status_labels = {
        'pending': '待收款',
        'partial': '部分收款',
        'paid': '已收款',
        'overdue': '逾期'
    }
    
    return render_template(
        'case/view.html',
        title='案件详情',
        case=case_obj,
        schedules=schedules,
        documents=documents,
        fees=fees,
        status_labels=status_labels,
        type_labels=type_labels,
        priority_labels=priority_labels,
        schedule_type_labels=schedule_type_labels,
        fee_type_labels=fee_type_labels,
        fee_status_labels=fee_status_labels
    )

@case.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('case.list'))
    
    case_obj = Case.query.get_or_404(id)
    
    schedules = Schedule.query.filter_by(case_id=id).count()
    documents = Document.query.filter_by(case_id=id).count()
    contracts = Contract.query.filter_by(case_id=id).count()
    fees = Fee.query.filter_by(case_id=id).count()
    
    if schedules > 0 or documents > 0 or contracts > 0 or fees > 0:
        error_msg = '该案件有关联数据，无法删除：'
        related_items = []
        if schedules > 0:
            related_items.append(f'{schedules}个日程')
        if documents > 0:
            related_items.append(f'{documents}份文书')
        if contracts > 0:
            related_items.append(f'{contracts}份合同')
        if fees > 0:
            related_items.append(f'{fees}条费用记录')
        error_msg += '、'.join(related_items)
        flash(error_msg, 'danger')
        return redirect(url_for('case.view', id=id))
    
    try:
        db.session.delete(case_obj)
        db.session.commit()
        flash('案件删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除案件失败: {str(e)}', 'danger')
    
    return redirect(url_for('case.list'))
