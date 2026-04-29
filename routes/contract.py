from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import Contract, Client, Case, User
from routes import ContractForm
from datetime import datetime
from sqlalchemy import or_

contract = Blueprint('contract', __name__)

def init_form_choices(form):
    clients = Client.query.all()
    form.client_id.choices = [(0, '请选择客户')] + [(c.id, c.name) for c in clients]
    
    cases = Case.query.all()
    form.case_id.choices = [(0, '无关联案件')] + [(c.id, f'{c.case_number} - {c.title}') for c in cases]

@contract.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search = request.args.get('search', '')
    status = request.args.get('status', '')
    contract_type = request.args.get('contract_type', '')
    
    query = Contract.query
    
    if search:
        query = query.filter(or_(
            Contract.title.contains(search),
            Contract.contract_number.contains(search)
        ))
    
    if status:
        query = query.filter_by(status=status)
    
    if contract_type:
        query = query.filter_by(contract_type=contract_type)
    
    pagination = query.order_by(Contract.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    contracts = pagination.items
    
    type_labels = {
        'retainer': '委托代理合同',
        'legal_advisor': '法律顾问合同',
        'consulting': '咨询合同',
        'other': '其他'
    }
    
    status_labels = {
        'draft': '草稿',
        'pending': '待审批',
        'signed': '已签订',
        'active': '履行中',
        'expired': '已过期',
        'terminated': '已终止'
    }
    
    return render_template(
        'contract/list.html',
        title='合同管理',
        contracts=contracts,
        pagination=pagination,
        type_labels=type_labels,
        status_labels=status_labels,
        search=search,
        status=status,
        contract_type=contract_type
    )

@contract.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    form = ContractForm()
    init_form_choices(form)
    
    if form.validate_on_submit():
        existing_contract = Contract.query.filter_by(contract_number=form.contract_number.data).first()
        if existing_contract:
            flash('合同编号已存在！', 'danger')
            return render_template('contract/create.html', form=form, title='新增合同')
        
        contract_obj = Contract(
            contract_number=form.contract_number.data,
            title=form.title.data,
            contract_type=form.contract_type.data,
            client_id=form.client_id.data if form.client_id.data > 0 else None,
            case_id=form.case_id.data if form.case_id.data > 0 else None,
            created_by=current_user.id,
            contract_amount=form.contract_amount.data,
            payment_method=form.payment_method.data,
            payment_terms=form.payment_terms.data,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            sign_date=form.sign_date.data,
            status=form.status.data,
            content=form.content.data,
            notes=form.notes.data
        )
        
        try:
            db.session.add(contract_obj)
            db.session.commit()
            flash('合同创建成功！', 'success')
            return redirect(url_for('contract.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'创建合同失败: {str(e)}', 'danger')
    
    return render_template('contract/create.html', form=form, title='新增合同')

@contract.route('/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    contract_obj = Contract.query.get_or_404(id)
    form = ContractForm(obj=contract_obj)
    init_form_choices(form)
    
    if form.validate_on_submit():
        if form.contract_number.data != contract_obj.contract_number:
            existing_contract = Contract.query.filter_by(contract_number=form.contract_number.data).first()
            if existing_contract:
                flash('合同编号已存在！', 'danger')
                return render_template('contract/edit.html', form=form, contract=contract_obj, title='编辑合同')
        
        contract_obj.contract_number = form.contract_number.data
        contract_obj.title = form.title.data
        contract_obj.contract_type = form.contract_type.data
        contract_obj.client_id = form.client_id.data if form.client_id.data > 0 else None
        contract_obj.case_id = form.case_id.data if form.case_id.data > 0 else None
        contract_obj.contract_amount = form.contract_amount.data
        contract_obj.payment_method = form.payment_method.data
        contract_obj.payment_terms = form.payment_terms.data
        contract_obj.start_date = form.start_date.data
        contract_obj.end_date = form.end_date.data
        contract_obj.sign_date = form.sign_date.data
        contract_obj.status = form.status.data
        contract_obj.content = form.content.data
        contract_obj.notes = form.notes.data
        
        try:
            db.session.commit()
            flash('合同更新成功！', 'success')
            return redirect(url_for('contract.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'更新合同失败: {str(e)}', 'danger')
    
    if request.method == 'GET':
        form.client_id.data = contract_obj.client_id or 0
        form.case_id.data = contract_obj.case_id or 0
    
    return render_template('contract/edit.html', form=form, contract=contract_obj, title='编辑合同')

@contract.route('/<int:id>/view')
@login_required
def view(id):
    contract_obj = Contract.query.get_or_404(id)
    
    type_labels = {
        'retainer': '委托代理合同',
        'legal_advisor': '法律顾问合同',
        'consulting': '咨询合同',
        'other': '其他'
    }
    
    status_labels = {
        'draft': '草稿',
        'pending': '待审批',
        'signed': '已签订',
        'active': '履行中',
        'expired': '已过期',
        'terminated': '已终止'
    }
    
    payment_method_labels = {
        'lump_sum': '一次性付款',
        'installment': '分期付款',
        'success_fee': '风险代理',
        'other': '其他'
    }
    
    return render_template(
        'contract/view.html',
        title='合同详情',
        contract=contract_obj,
        type_labels=type_labels,
        status_labels=status_labels,
        payment_method_labels=payment_method_labels
    )

@contract.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('contract.list'))
    
    contract_obj = Contract.query.get_or_404(id)
    
    try:
        db.session.delete(contract_obj)
        db.session.commit()
        flash('合同删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除合同失败: {str(e)}', 'danger')
    
    return redirect(url_for('contract.list'))
