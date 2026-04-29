from flask import Blueprint, render_template, redirect, url_for, flash, request, send_from_directory, current_app
from flask_login import login_required, current_user
from extensions import db
from models import Document, Case
from datetime import datetime
from sqlalchemy import or_
import os
from werkzeug.utils import secure_filename

document = Blueprint('document', __name__)

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt', 'jpg', 'jpeg', 'png', 'xls', 'xlsx'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_case_choices():
    cases = Case.query.all()
    return [(0, '无关联案件')] + [(c.id, f'{c.case_number} - {c.title}') for c in cases]

@document.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search = request.args.get('search', '')
    document_type = request.args.get('document_type', '')
    case_id = request.args.get('case_id', 0, type=int)
    
    query = Document.query
    
    if search:
        query = query.filter(or_(
            Document.title.contains(search),
            Document.file_name.contains(search)
        ))
    
    if document_type:
        query = query.filter_by(document_type=document_type)
    
    if case_id > 0:
        query = query.filter_by(case_id=case_id)
    
    pagination = query.order_by(Document.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    documents = pagination.items
    
    type_labels = {
        'complaint': '起诉状',
        'answer': '答辩状',
        'evidence': '证据材料',
        'contract': '合同',
        'judgment': '判决书',
        'ruling': '裁定书',
        'other': '其他'
    }
    
    cases = Case.query.all()
    
    return render_template(
        'document/list.html',
        title='文书管理',
        documents=documents,
        pagination=pagination,
        type_labels=type_labels,
        cases=cases,
        search=search,
        document_type=document_type,
        case_id=case_id
    )

@document.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('没有选择文件！', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        
        if file.filename == '':
            flash('没有选择文件！', 'danger')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            filename = f"{timestamp}_{filename}"
            
            upload_folder = current_app.config['UPLOAD_FOLDER']
            if not os.path.exists(upload_folder):
                os.makedirs(upload_folder)
            
            file_path = os.path.join(upload_folder, filename)
            file.save(file_path)
            
            file_size = os.path.getsize(file_path)
            file_type = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
            
            title = request.form.get('title', filename)
            document_type = request.form.get('document_type', 'other')
            case_id = request.form.get('case_id', 0, type=int)
            description = request.form.get('description', '')
            version = request.form.get('version', '1.0')
            is_confidential = request.form.get('is_confidential') == 'on'
            
            doc = Document(
                title=title,
                document_type=document_type,
                case_id=case_id if case_id > 0 else None,
                uploaded_by=current_user.id,
                file_name=filename,
                file_path=file_path,
                file_size=file_size,
                file_type=file_type,
                description=description,
                version=version,
                is_confidential=is_confidential
            )
            
            try:
                db.session.add(doc)
                db.session.commit()
                flash('文书上传成功！', 'success')
                return redirect(url_for('document.list'))
            except Exception as e:
                db.session.rollback()
                if os.path.exists(file_path):
                    os.remove(file_path)
                flash(f'上传失败: {str(e)}', 'danger')
        else:
            flash('不允许的文件类型！', 'danger')
    
    cases = get_case_choices()
    
    type_choices = [
        ('complaint', '起诉状'),
        ('answer', '答辩状'),
        ('evidence', '证据材料'),
        ('contract', '合同'),
        ('judgment', '判决书'),
        ('ruling', '裁定书'),
        ('other', '其他')
    ]
    
    return render_template(
        'document/upload.html',
        title='上传文书',
        cases=cases,
        type_choices=type_choices
    )

@document.route('/<int:id>/view')
@login_required
def view(id):
    doc = Document.query.get_or_404(id)
    
    type_labels = {
        'complaint': '起诉状',
        'answer': '答辩状',
        'evidence': '证据材料',
        'contract': '合同',
        'judgment': '判决书',
        'ruling': '裁定书',
        'other': '其他'
    }
    
    return render_template(
        'document/view.html',
        title='文书详情',
        document=doc,
        type_labels=type_labels
    )

@document.route('/<int:id>/download')
@login_required
def download(id):
    doc = Document.query.get_or_404(id)
    
    if not os.path.exists(doc.file_path):
        flash('文件不存在！', 'danger')
        return redirect(url_for('document.list'))
    
    upload_folder = current_app.config['UPLOAD_FOLDER']
    filename = os.path.basename(doc.file_path)
    
    return send_from_directory(
        upload_folder,
        filename,
        as_attachment=True,
        download_name=doc.title
    )

@document.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('document.list'))
    
    doc = Document.query.get_or_404(id)
    file_path = doc.file_path
    
    try:
        db.session.delete(doc)
        db.session.commit()
        
        if os.path.exists(file_path):
            os.remove(file_path)
        
        flash('文书删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除失败: {str(e)}', 'danger')
    
    return redirect(url_for('document.list'))
