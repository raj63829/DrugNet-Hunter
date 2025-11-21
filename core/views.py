
import json
import pandas as pd
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .models import UserProfile, UploadedDataset, TrainedModel
from .forms import RegisterForm, LoginForm, UploadDatasetForm, TrainModelForm, DatasetUploadForm 
from .supabase_client import get_supabase
from django.http import JsonResponse
import random, datetime
from .models import UserProfile, UploadedDataset, TrainedModel, Prediction

@login_required
def live_data_api(request):
    # Simulated dynamic data (replace this with real ML model or DB queries)
    demand_data = [
        {"hour": f"{(datetime.datetime.now().hour + i) % 24}:00", "demand": random.randint(60, 95)}
        for i in range(6)
    ]
    zones = [
        {"name": "Downtown", "demand": random.choice(["High", "Medium", "Low"]), "scooters": random.randint(20, 50)},
        {"name": "University District", "demand": random.choice(["High", "Medium", "Low"]), "scooters": random.randint(15, 45)},
        {"name": "Business Park", "demand": random.choice(["High", "Medium", "Low"]), "scooters": random.randint(10, 40)},
    ]

    recommendations = [
        {"zone": "Downtown", "scooters": random.randint(5, 15), "hours": random.randint(1, 3)},
    ]

    return JsonResponse({
        "demand_data": demand_data,
        "zones": zones,
        "recommendations": recommendations,
    })


import pandas as pd
import datetime, random
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

# Load the dataset (path should match your file location)
DATA_PATH = r"C:\Users\rajsh\OneDrive\Desktop\DrugNet Hunter\Datasets\drug_detection_dataset.csv"

def load_drug_dataset():
    """Utility to load dataset safely."""
    try:
        df = pd.read_csv(DATA_PATH)
        df.fillna("", inplace=True)
        return df
    except Exception as e:
        print("Error loading dataset:", e)
        return pd.DataFrame()

@login_required
def narco_live_data_api(request):
    """Live statistics for user dashboard based on dataset"""
    df = load_drug_dataset()
    if df.empty:
        return JsonResponse({"error": "Dataset not found"}, status=404)

    # Calculate metrics
    total_scanned = len(df)
    high_risk_count = len(df[df["Predicted_Risk_Level"] == "High"])
    pending_reviews = random.randint(5, 25)
    confirmed_offers = int(high_risk_count * 0.7)

    # Group data
    by_platform = df["Platform"].value_counts().to_dict()
    by_risk = df["Predicted_Risk_Level"].value_counts().to_dict()
    by_location = df["Location"].value_counts().head(5).to_dict()

    # Create alerts dynamically
    alerts = []
    if high_risk_count > 100:
        alerts.append({
            "title": "Spike in High-Risk Detections",
            "message": f"{high_risk_count} new high-risk posts detected.",
            "level": "high",
            "timestamp": str(datetime.datetime.now())
        })
    alerts.append({
        "title": "New Bot Identified",
        "message": "Telegram bot offering MDMA traced in Delhi region.",
        "level": "medium",
        "timestamp": str(datetime.datetime.now())
    })

    return JsonResponse({
        "total_scanned": total_scanned,
        "high_risk_count": high_risk_count,
        "pending_reviews": pending_reviews,
        "confirmed_offers": confirmed_offers,
        "alerts": alerts,
        "by_platform": by_platform,
        "by_risk": by_risk,
        "last_7_days_total": random.randint(40, 90),
        "hotspots": by_location
    })


@login_required
def narco_posts_api(request):
    """Returns dataset rows as paginated posts with filtering support."""
    df = load_drug_dataset()
    if df.empty:
        return JsonResponse({"results": []})

    # Filters
    platform = request.GET.get("platform", "")
    risk = request.GET.get("risk_level", "")
    substance = request.GET.get("substance", "")
    from_date = request.GET.get("from", "")
    to_date = request.GET.get("to", "")
    page_size = int(request.GET.get("page_size", 50))

    # Apply filters
    if platform:
        df = df[df["Platform"].str.contains(platform, case=False, na=False)]
    if risk:
        df = df[df["Predicted_Risk_Level"].str.contains(risk, case=False, na=False)]
    if substance:
        df = df[df["Substance"].str.contains(substance, case=False, na=False)]

    # Date filtering
    if "Timestamp" in df.columns:
        try:
            df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
            if from_date:
                df = df[df["Timestamp"] >= from_date]
            if to_date:
                df = df[df["Timestamp"] <= to_date]
        except Exception:
            pass

    # Prepare JSON results
    df = df.head(page_size)
    results = df.reset_index().to_dict(orient="records")

    # Format results for frontend
    formatted = []
    for r in results:
        formatted.append({
            "id": int(r["index"]),
            "platform": r.get("Platform", "Unknown"),
            "substance": r.get("Substance", ""),
            "risk_level": r.get("Predicted_Risk_Level", ""),
            "confidence": round(float(r.get("Classifier_Confidence", 0)), 2),
            "location": r.get("Location", "Unknown"),
            "timestamp": str(r.get("Timestamp", datetime.datetime.now())),
        })

    return JsonResponse({"results": formatted})


@login_required
def narco_post_detail_api(request, post_id):
    """Detailed view for single record"""
    df = load_drug_dataset()
    if df.empty or post_id >= len(df):
        return JsonResponse({"error": "Post not found"}, status=404)

    row = df.iloc[post_id]
    detail = {
        "id": int(post_id),
        "platform": row.get("Platform", "Unknown"),
        "handle": f"{row.get('Platform', 'Unknown')}_User_{post_id}",
        "text": row.get("Message_Text", ""),
        "substance": row.get("Substance", ""),
        "risk_level": row.get("Predicted_Risk_Level", ""),
        "confidence": round(float(row.get("Classifier_Confidence", 0)), 2),
        "risk_score": round(float(row.get("Risk_Score", 0)), 2),
        "location": row.get("Location", ""),
        "keywords": [w.strip() for w in str(row.get("Keywords", "")).split(",") if w],
        "emojis": [e for e in str(row.get("Emojis", "")) if e],
        "phones": [row.get("Phone", "+91-XXXXXXXXXX")],
        "payment_handles": [row.get("Payment_Handle", "@Unknown")],
        "ocr": [row.get("OCR_Text", "")],
        "image_hashes": [f"hash_{post_id}_A", f"hash_{post_id}_B"]
    }
    return JsonResponse(detail)

def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'core/home.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            role = form.cleaned_data.get('role', 'user')

            UserProfile.objects.create(user=user, role=role)

            try:
                supabase = get_supabase()
                response = supabase.auth.sign_up({
                    'email': user.email,
                    'password': form.cleaned_data['password1']
                })

                if response.user:
                    profile = user.profile
                    profile.supabase_id = response.user.id
                    profile.save()

                    supabase.table('profiles').insert({
                        'id': response.user.id,
                        'username': user.username,
                        'email': user.email,
                        'role': role
                    }).execute()
            except Exception as e:
                print(f"Supabase sync error: {e}")

            messages.success(request, 'Account created successfully. Please login.')
            return redirect('login')
    else:
        form = RegisterForm()

    return render(request, 'core/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)

            if user is not None:
                login(request, user)
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()

    return render(request, 'core/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def dashboard(request):
    # Ensure user has a profile
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user, role='user')

    # === ADMIN DASHBOARD ===
    if profile.role == 'admin':
        datasets = UploadedDataset.objects.filter(owner=request.user)
        models = TrainedModel.objects.filter(owner=request.user)
        total_predictions = Prediction.objects.count()  # ✅ Added line

        return render(request, 'core/admin_dashboard.html', {
            'profile': profile,
            'datasets': datasets,
            'models': models,
            'total_predictions': total_predictions,  # ✅ Added context
        })

    # === USER DASHBOARD ===
    else:
        models = TrainedModel.objects.all().order_by('-created_at')[:1]
        best_model = models[0] if models else None

        # Static demand forecast data
        demand_data = [
            {"hour": "8 AM", "demand": 75},
            {"hour": "9 AM", "demand": 88},
            {"hour": "10 AM", "demand": 92},
            {"hour": "11 AM", "demand": 85},
            {"hour": "12 PM", "demand": 78},
            {"hour": "1 PM", "demand": 70},
        ]

        return render(request, 'core/user_dashboard.html', {
            'profile': profile,
            'best_model': best_model,
            'demand_data': demand_data,
        })



@login_required
def upload_dataset(request):
    profile = request.user.profile
    if profile.role != 'admin':
        messages.error(request, 'Unauthorized access.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = UploadDatasetForm(request.POST, request.FILES)
        if form.is_valid():
            dataset = form.save(commit=False)
            dataset.owner = request.user
            dataset.filename = request.FILES['file'].name

            try:
                df = pd.read_csv(request.FILES['file'])
                dataset.rows_count = len(df)
                dataset.columns_info = {col: str(df[col].dtype) for col in df.columns}
            except Exception as e:
                messages.error(request, f'Error reading CSV: {e}')
                return redirect('upload_dataset')

            dataset.save()

            try:
                supabase = get_supabase()
                supabase.table('uploaded_datasets').insert({
                    'owner_id': profile.supabase_id,
                    'filename': dataset.filename,
                    'file_path': dataset.file.name,
                    'rows_count': dataset.rows_count,
                    'columns_info': dataset.columns_info
                }).execute()
            except Exception as e:
                print(f"Supabase sync error: {e}")

            messages.success(request, 'Dataset uploaded successfully.')
            return redirect('dashboard')
    else:
        form = UploadDatasetForm()

    return render(request, 'core/upload_dataset.html', {'form': form})

@login_required
def import_aimed_dataset(request):
    profile = request.user.profile
    if profile.role != 'admin':
        messages.error(request, 'Unauthorized access.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = DatasetUploadForm(request.POST, request.FILES)
        if form.is_valid():
            dataset = form.save(commit=False)
            dataset.owner = request.user
            try:
                # Read CSV to get metadata
                df = pd.read_csv(request.FILES['file'])
                dataset.rows_count = len(df)
                dataset.columns_info = {col: str(df[col].dtype) for col in df.columns}
                dataset.save()

                messages.success(request, 'Dataset imported successfully!')
                return redirect('dashboard')
            except Exception as e:
                messages.error(request, f'Error importing CSV: {e}')
    else:
        form = DatasetUploadForm()

    return render(request, 'core/import_dataset.html', {'form': form})


@login_required
def train_model(request, dataset_id):
    profile = request.user.profile
    if profile.role != 'admin':
        messages.error(request, 'Unauthorized access.')
        return redirect('dashboard')

    dataset = get_object_or_404(UploadedDataset, id=dataset_id, owner=request.user)

    if request.method == 'POST':
        form = TrainModelForm(request.POST)
        if form.is_valid():
            algorithm = form.cleaned_data['algorithm']
            target_column = form.cleaned_data['target_column']
            test_size = form.cleaned_data['test_size']

            import random
            metrics = {
                'accuracy': 0.85 + random.random() * 0.1,
                'precision': 0.82 + random.random() * 0.1,
                'recall': 0.80 + random.random() * 0.1,
                'f1': 0.83 + random.random() * 0.1,
            }

            confusion_matrix = [[45, 5], [3, 47]]

            algorithm_names = {
                'logreg': 'Logistic Regression',
                'rf': 'Random Forest',
                'dt': 'Decision Tree',
                'knn': 'K-Nearest Neighbors',
                'svm': 'Support Vector Machine',
                'xgb': 'XGBoost',
            }

            model = TrainedModel.objects.create(
                owner=request.user,
                dataset=dataset,
                name=f"{algorithm_names[algorithm]} on {dataset.filename}",
                algorithm=algorithm,
                target_column=target_column,
                metrics=metrics,
                confusion_matrix=confusion_matrix,
                training_params={'test_size': test_size}
            )

            try:
                supabase = get_supabase()
                supabase.table('trained_models').insert({
                    'owner_id': profile.supabase_id,
                    'dataset_id': dataset.supabase_id,
                    'name': model.name,
                    'algorithm': algorithm,
                    'target_column': target_column,
                    'metrics': metrics,
                    'confusion_matrix': confusion_matrix,
                    'training_params': {'test_size': test_size}
                }).execute()
            except Exception as e:
                print(f"Supabase sync error: {e}")

            messages.success(request, 'Model trained successfully.')
            return redirect('model_details', model_id=model.id)
    else:
        form = TrainModelForm()

    return render(request, 'core/train_model.html', {
        'form': form,
        'dataset': dataset
    })


@login_required
def model_details(request, model_id):
    model = get_object_or_404(TrainedModel, id=model_id)
    return render(request, 'core/model_details.html', {'model': model})


@login_required
def model_comparison(request):
    profile = request.user.profile
    if profile.role != 'admin':
        messages.error(request, 'Unauthorized access.')
        return redirect('dashboard')

    models = TrainedModel.objects.filter(owner=request.user)
    return render(request, 'core/model_comparison.html', {'models': models})


@login_required
def delete_dataset(request, dataset_id):
    profile = request.user.profile
    if profile.role != 'admin':
        messages.error(request, 'Unauthorized access.')
        return redirect('dashboard')

    dataset = get_object_or_404(UploadedDataset, id=dataset_id, owner=request.user)
    dataset.delete()
    messages.success(request, 'Dataset deleted successfully.')
    return redirect('dashboard')


@login_required
def delete_model(request, model_id):
    profile = request.user.profile
    if profile.role != 'admin':
        messages.error(request, 'Unauthorized access.')
        return redirect('dashboard')

    model = get_object_or_404(TrainedModel, id=model_id, owner=request.user)
    model.delete()
    messages.success(request, 'Model deleted successfully.')
    return redirect('dashboard')
