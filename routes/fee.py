from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import Fee, Payment, Client, Case
from routes import FeeForm, PaymentForm
from datetime import datetime, date
from sqlalchemy import or_

fee = Blueprint('fee', __name__)

def init_fee_form_choices(form):
    clients = Client.query.all()
    form.client_id.choices = [(0, '请选择客户')] + [(c.id, c.name) for c in clients]
    
    cases = Case.query.all()
    form.case_id.choices = [(0, '无关联案件')] + [(c.id, f'{c.case_number} - {c.title}') for c in cases]

def generate_fee_number():
    today = date.today()
    prefix = f"FEE{today.strftime('%Y%m%d')}"
    
    last_fee = Fee.query.filter(
        Fee.fee_number.like(f'{prefix}%')
    ).order_by(Fee.fee_number.desc()).first()
    
    if last_fee:
        try:
            seq = int(last_fee.fee_number[-3:]) + 1
        except:
            seq = 1
    else:
        seq = 1
    
    return f'{prefix}{seq:03d}'

def generate_payment_number():
    today = date.today()
    prefix = f"PAY{today.strftime('%Y%m%d')}"
    
    last_payment = Payment.query.filter(
        Payment.payment_number.like(f'{prefix}%')
    ).order_by(Payment.payment_number.desc()).first()
    
    if last_payment:
        try:
            seq = int(last_payment.payment_number[-3:]) + 1
        except:
            seq = 1
    else:
        seq = 1
    
    return f'{prefix}{seq:03d}'

@fee.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search = request.args.get('search', '')
    status = request.args.get('status', '')
    fee_type = request.args.get('fee_type', '')
    
    query = Fee.query
    
    if search:
        query = query.filter(or_(
            Fee.description.contains(search),
            Fee.fee_number.contains(search),
            Fee.invoice_number.contains(search)
        ))
    
    if status:
        query = query.filter_by(status=status)
    
    if fee_type:
        query = query.filter_by(fee_type=fee_type)
    
    pagination = query.order_by(Fee.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    fees = pagination.items
    
    type_labels = {
        'agency_fee': '代理费',
        'legal_advisor_fee': '法律顾问费',
        'consulting_fee': '咨询费',
        'travel_expense': '差旅费',
        'court_fee': '诉讼费',
        'other': '其他'
    }
    
    status_labels = {
        'pending': '待收款',
        'partial': '部分收款',
        'paid': '已收款',
        'overdue': '逾期'
    }
    
    return render_template(
        'fee/list.html',
        title='费用管理',
        fees=fees,
        pagination=pagination,
        type_labels=type_labels,
        status_labels=status_labels,
        search=search,
        status=status,
        fee_type=fee_type
    )

@fee.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    form = FeeForm()
    init_fee_form_choices(form)
    
    if request.method == 'GET':
        form.fee_number.data = generate_fee_number()
        form.status.data = 'pending'
    
    if form.validate_on_submit():
        existing_fee = Fee.query.filter_by(fee_number=form.fee_number.data).first()
        if existing_fee:
            flash('费用编号已存在！', 'danger')
            return render_template('fee/create.html', form=form, title='新增费用')
        
        amount = form.amount.data or 0.0
        tax_rate = form.tax_rate.data or 0.0
        tax_amount = amount * tax_rate / 100
        total_amount = amount + tax_amount
        
        fee_obj = Fee(
            fee_number=form.fee_number.data,
            description=form.description.data,
            fee_type=form.fee_type.data,
            client_id=form.client_id.data if form.client_id.data > 0 else None,
            case_id=form.case_id.data if form.case_id.data > 0 else None,
            amount=amount,
            tax_rate=tax_rate,
            tax_amount=tax_amount,
            total_amount=total_amount,
            paid_amount=0.0,
            balance=total_amount,
            status=form.status.data,
            due_date=form.due_date.data,
            payment_method=form.payment_method.data,
            invoice_number=form.invoice_number.data,
            invoice_date=form.invoice_date.data,
            notes=form.notes.data
        )
        
        try:
            db.session.add(fee_obj)
            db.session.commit()
            flash('费用创建成功！', 'success')
            return redirect(url_for('fee.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'创建费用失败: {str(e)}', 'danger')
    
    return render_template('fee/create.html', form=form, title='新增费用')

@fee.route('/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    fee_obj = Fee.query.get_or_404(id)
    form = FeeForm(obj=fee_obj)
    init_fee_form_choices(form)
    
    if form.validate_on_submit():
        if form.fee_number.data != fee_obj.fee_number:
            existing_fee = Fee.query.filter_by(fee_number=form.fee_number.data).first()
            if existing_fee:
                flash('费用编号已存在！', 'danger')
                return render_template('fee/edit.html', form=form, fee=fee_obj, title='编辑费用')
        
        amount = form.amount.data or 0.0
        tax_rate = form.tax_rate.data or 0.0
        tax_amount = amount * tax_rate / 100
        total_amount = amount + tax_amount
        
        fee_obj.fee_number = form.fee_number.data
        fee_obj.description = form.description.data
        fee_obj.fee_type = form.fee_type.data
        fee_obj.client_id = form.client_id.data if form.client_id.data > 0 else None
        fee_obj.case_id = form.case_id.data if form.case_id.data > 0 else None
        fee_obj.amount = amount
        fee_obj.tax_rate = tax_rate
        fee_obj.tax_amount = tax_amount
        fee_obj.total_amount = total_amount
        fee_obj.balance = total_amount - fee_obj.paid_amount
        fee_obj.status = form.status.data
        fee_obj.due_date = form.due_date.data
        fee_obj.payment_method = form.payment_method.data
        fee_obj.invoice_number = form.invoice_number.data
        fee_obj.invoice_date = form.invoice_date.data
        fee_obj.notes = form.notes.data
        
        try:
            db.session.commit()
            flash('费用更新成功！', 'success')
            return redirect(url_for('fee.list'))
        except Exception as e:
            db.session.rollback()
            flash(f'更新费用失败: {str(e)}', 'danger')
    
    if request.method == 'GET':
        form.client_id.data = fee_obj.client_id or 0
        form.case_id.data = fee_obj.case_id or 0
    
    return render_template('fee/edit.html', form=form, fee=fee_obj, title='编辑费用')

@fee.route('/<int:id>/view')
@login_required
def view(id):
    fee_obj = Fee.query.get_or_404(id)
    payments = Payment.query.filter_by(fee_id=id).order_by(Payment.payment_date.desc()).all()
    
    type_labels = {
        'agency_fee': '代理费',
        'legal_advisor_fee': '法律顾问费',
        'consulting_fee': '咨询费',
        'travel_expense': '差旅费',
        'court_fee': '诉讼费',
        'other': '其他'
    }
    
    status_labels = {
        'pending': '待收款',
        'partial': '部分收款',
        'paid': '已收款',
        'overdue': '逾期'
    }
    
    payment_method_labels = {
        'cash': '现金',
        'bank_transfer': '银行转账',
        'check': '支票',
        'wechat': '微信',
        'alipay': '支付宝',
        'other': '其他'
    }
    
    return render_template(
        'fee/view.html',
        title='费用详情',
        fee=fee_obj,
        payments=payments,
        type_labels=type_labels,
        status_labels=status_labels,
        payment_method_labels=payment_method_labels
    )

@fee.route('/<int:id>/payment', methods=['GET', 'POST'])
@login_required
def add_payment(id):
    fee_obj = Fee.query.get_or_404(id)
    form = PaymentForm()
    
    if request.method == 'GET':
        form.payment_number.data = generate_payment_number()
        form.amount.data = fee_obj.balance
    
    if form.validate_on_submit():
        existing_payment = Payment.query.filter_by(payment_number=form.payment_number.data).first()
        if existing_payment:
            flash('付款编号已存在！', 'danger')
            return render_template('fee/payment.html', form=form, fee=fee_obj, title='添加付款')
        
        payment_amount = form.amount.data or 0.0
        if payment_amount > fee_obj.balance:
            flash('付款金额不能大于剩余金额！', 'danger')
            return render_template('fee/payment.html', form=form, fee=fee_obj, title='添加付款')
        
        payment = Payment(
            payment_number=form.payment_number.data,
            fee_id=id,
            amount=payment_amount,
            payment_date=form.payment_date.data,
            payment_method=form.payment_method.data,
            bank_name=form.bank_name.data,
            bank_account=form.bank_account.data,
            receipt_number=form.receipt_number.data,
            description=form.description.data,
            notes=form.notes.data
        )
        
        try:
            db.session.add(payment)
            
            fee_obj.paid_amount += payment_amount
            fee_obj.balance = fee_obj.total_amount - fee_obj.paid_amount
            
            if fee_obj.balance <= 0:
                fee_obj.status = 'paid'
            elif fee_obj.paid_amount > 0:
                fee_obj.status = 'partial'
            
            db.session.commit()
            flash('付款记录添加成功！', 'success')
            return redirect(url_for('fee.view', id=id))
        except Exception as e:
            db.session.rollback()
            flash(f'添加付款失败: {str(e)}', 'danger')
    
    return render_template('fee/payment.html', form=form, fee=fee_obj, title='添加付款')

@fee.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('fee.list'))
    
    fee_obj = Fee.query.get_or_404(id)
    
    related_payments = Payment.query.filter_by(fee_id=id).first()
    if related_payments:
        flash('该费用有相关付款记录，无法删除！', 'danger')
        return redirect(url_for('fee.view', id=id))
    
    try:
        db.session.delete(fee_obj)
        db.session.commit()
        flash('费用删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除费用失败: {str(e)}', 'danger')
    
    return redirect(url_for('fee.list'))
