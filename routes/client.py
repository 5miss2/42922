from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import Client, Case, Fee, Contract
from routes import ClientForm
from sqlalchemy import or_

client = Blueprint('client', __name__)

@client.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search = request.args.get('search', '')
    client_type = request.args.get('client_type', '')
    
    query = Client.query
    
    if search:
        query = query.filter(or_(
            Client.name.contains(search),
            Client.id_card.contains(search),
            Client.phone.contains(search)
        ))
    
    if client_type:
        query = query.filter_by(client_type=client_type)
    
    pagination = query.order_by(Client.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    clients = pagination.items
    
    type_labels = {
        'individual': '个人',
        'company': '企业'
    }
    
    return render_template(
        'client/list.html',
        title='客户管理',
        clients=clients,
        pagination=pagination,
        type_labels=type_labels,
        search=search,
        client_type=client_type
    )

@client.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    form = ClientForm()
    
    if form.validate_on_submit():
        if form.id_card.data:
            existing_client = Client.query.filter_by(id_card=form.id_card.data).first()
            if existing_client:
                flash('身份证号/统一社会信用代码已存在！', 'danger')
                return render_template('client/create.html', form=form, title='新增客户')
        
        client_obj = Client(
            name=form.name.data,
            client_type=form.client_type.data,
            id_card=form.id_card.data,
            phone=form.phone.data,
            email=form.email.data,
            address=form.address.data,
            contact_person=form.contact_person.data,
            contact_phone=form.contact_phone.data,
            notes=form.notes.data
        )
        
        try:
            db.session.add(client_obj)
            db.session.commit()
            flash('客户创建成功！', 'success')
            return redirect(url_for('client.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'创建客户失败: {str(e)}', 'danger')
    
    return render_template('client/create.html', form=form, title='新增客户')

@client.route('/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    client_obj = Client.query.get_or_404(id)
    form = ClientForm(obj=client_obj)
    
    if form.validate_on_submit():
        if form.id_card.data and form.id_card.data != client_obj.id_card:
            existing_client = Client.query.filter_by(id_card=form.id_card.data).first()
            if existing_client:
                flash('身份证号/统一社会信用代码已存在！', 'danger')
                return render_template('client/edit.html', form=form, client=client_obj, title='编辑客户')
        
        client_obj.name = form.name.data
        client_obj.client_type = form.client_type.data
        client_obj.id_card = form.id_card.data
        client_obj.phone = form.phone.data
        client_obj.email = form.email.data
        client_obj.address = form.address.data
        client_obj.contact_person = form.contact_person.data
        client_obj.contact_phone = form.contact_phone.data
        client_obj.notes = form.notes.data
        
        try:
            db.session.commit()
            flash('客户信息更新成功！', 'success')
            return redirect(url_for('client.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'更新客户失败: {str(e)}', 'danger')
    
    return render_template('client/edit.html', form=form, client=client_obj, title='编辑客户')

@client.route('/<int:id>/view')
@login_required
def view(id):
    client_obj = Client.query.get_or_404(id)
    
    cases = Case.query.filter_by(client_id=id).order_by(Case.created_at.desc()).all()
    fees = Fee.query.filter_by(client_id=id).order_by(Fee.created_at.desc()).all()
    contracts = Contract.query.filter_by(client_id=id).order_by(Contract.created_at.desc()).all()
    
    type_labels = {
        'individual': '个人',
        'company': '企业'
    }
    
    case_status_labels = {
        'pending': '待处理',
        'processing': '处理中',
        'closed': '已结案',
        'suspended': '暂停',
        'appeal': '上诉中'
    }
    
    case_type_labels = {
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
    
    fee_status_labels = {
        'pending': '待收款',
        'partial': '部分收款',
        'paid': '已收款',
        'overdue': '逾期'
    }
    
    contract_status_labels = {
        'draft': '草稿',
        'pending': '待审批',
        'signed': '已签订',
        'active': '履行中',
        'expired': '已过期',
        'terminated': '已终止'
    }
    
    return render_template(
        'client/view.html',
        title='客户详情',
        client=client_obj,
        cases=cases,
        fees=fees,
        contracts=contracts,
        type_labels=type_labels,
        case_status_labels=case_status_labels,
        case_type_labels=case_type_labels,
        fee_status_labels=fee_status_labels,
        contract_status_labels=contract_status_labels
    )

@client.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('client.list'))
    
    client_obj = Client.query.get_or_404(id)
    
    related_cases = Case.query.filter_by(client_id=id).first()
    if related_cases:
        flash('该客户有关联案件，无法删除！', 'danger')
        return redirect(url_for('client.view', id=id))
    
    try:
        db.session.delete(client_obj)
        db.session.commit()
        flash('客户删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除客户失败: {str(e)}', 'danger')
    
    return redirect(url_for('client.list'))
