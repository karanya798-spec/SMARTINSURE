document.addEventListener('DOMContentLoaded', function () {
  const navLinks = document.querySelectorAll('.main-nav a, .nav-list a, .admin-nav a');
  navLinks.forEach((link) => {
    if (link.href && window.location.pathname.endsWith(link.getAttribute('href'))) {
      link.classList.add('active');
    }
  });

  if (typeof Chart !== 'undefined') {
    const bars = document.getElementById('customerGrowthChart');
    const sales = document.getElementById('policySalesChart');
    const claimsStatus = document.getElementById('claimsStatusChart');
    const claimsType = document.getElementById('claimsTypeChart');
    const fraud = document.getElementById('fraudChart');
    const revenue = document.getElementById('revenueChart');

    if (bars) {
      new Chart(bars, {
        type: 'line',
        data: {
          labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul'],
          datasets: [{
            label: 'Customers',
            data: [120, 210, 260, 390, 470, 580, 760],
            borderColor: '#2a5ea8',
            backgroundColor: 'rgba(42,94,168,0.12)',
            tension: 0.35,
            fill: true
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true } }
        }
      });
    }

    if (sales) {
      new Chart(sales, {
        type: 'bar',
        data: {
          labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
          datasets: [{
            label: 'Policies Sold',
            data: [15, 21, 27, 31, 40, 52],
            backgroundColor: ['#d7b15a', '#c99d42', '#d7b15a', '#c99d42', '#d7b15a', '#c99d42']
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true } }
        }
      });
    }

    if (claimsStatus) {
      new Chart(claimsStatus, {
        type: 'doughnut',
        data: {
          labels: ['Approved', 'Pending', 'Rejected'],
          datasets: [{
            data: [48, 32, 20],
            backgroundColor: ['#2a5ea8', '#d7b15a', '#c75d5d']
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: 'bottom' } }
        }
      });
    }

    if (claimsType) {
      new Chart(claimsType, {
        type: 'polarArea',
        data: {
          labels: ['Health', 'Accident', 'Vehicle', 'Life', 'Travel'],
          datasets: [{
            data: [32, 21, 18, 15, 14],
            backgroundColor: ['#163b69', '#2a5ea8', '#d7b15a', '#5b7dbd', '#e5c979']
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: 'bottom' } }
        }
      });
    }

    if (fraud) {
      new Chart(fraud, {
        type: 'radar',
        data: {
          labels: ['Pattern', 'Amount', 'History', 'Docs', 'Velocity'],
          datasets: [{
            label: 'Fraud Risk',
            data: [78, 83, 69, 74, 88],
            backgroundColor: 'rgba(199,93,93,0.2)',
            borderColor: '#c75d5d',
            pointBackgroundColor: '#c75d5d'
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scale: { ticks: { beginAtZero: true, max: 100 } }
        }
      });
    }

    if (revenue) {
      new Chart(revenue, {
        type: 'bar',
        data: {
          labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
          datasets: [{
            label: 'Revenue (₹ Cr)',
            data: [12, 17, 15, 24, 29, 35],
            backgroundColor: ['#163b69', '#2a5ea8', '#d7b15a', '#163b69', '#2a5ea8', '#d7b15a']
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true } }
        }
      });
    }
  }

  const currentYear = document.getElementById('currentYear');
  if (currentYear) {
    currentYear.textContent = new Date().getFullYear();
  }

  // Recommendations form handling (if present on the page)
  const profileForm = document.getElementById('profileForm');
  const recommendationsContainer = document.getElementById('recommendationsContainer');
  if (profileForm && recommendationsContainer) {
    profileForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const form = e.target;
      const data = new FormData(form);
      const profile = {
        age: parseInt(data.get('age') || 0, 10),
        income: parseInt(data.get('income') || 0, 10),
        dependents: parseInt(data.get('dependents') || 0, 10),
        desired_coverage: parseInt(data.get('desired_coverage') || 0, 10),
        health_conditions: (data.get('health_conditions') || '').toString().split(',').map(s => s.trim()).filter(Boolean),
        owns_vehicle: data.get('owns_vehicle') === 'on' || data.get('owns_vehicle') === 'true'
      };

      recommendationsContainer.innerHTML = '<div>Loading recommendations…</div>';

      try {
        const res = await fetch('http://127.0.0.1:8001/api/profile', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(profile)
        });
        if (!res.ok) throw new Error('API error ' + res.status);
        const body = await res.json();
        const recs = body.recommendations || [];
        // expose for modal lookup
        window._lastRecs = recs.reduce((m, r) => { m[r.policy_id] = r; return m; }, {});
        // render risk profile above recommendations
        const existingRisk = document.getElementById('riskProfileContainer');
        const riskHtml = body.risk_profile ? `<div id="riskProfileContainer" class="card risk-card"><h4>Risk Profile — Score: ${body.risk_profile.score}%</h4><ul>${(body.risk_profile.reasons||[]).map(rr=>`<li>${rr}</li>`).join('')}</ul></div>` : '';
        if (!existingRisk) {
          recommendationsContainer.insertAdjacentHTML('beforebegin', riskHtml);
        } else {
          existingRisk.outerHTML = riskHtml;
        }
        if (recs.length === 0) {
          recommendationsContainer.innerHTML = '<div>No recommendations found.</div>';
          return;
        }
        recommendationsContainer.innerHTML = recs.map(r => {
          const covLabel = r.coverage >= 100 ? `₹${r.coverage/100}L` : `₹${r.coverage}K`;
          const breakdown = r.breakdown ? Object.entries(r.breakdown).map(([k,v]) => `<li><strong>${k.replace(/_/g,' ')}:</strong> ${v.reason} (${v.score})</li>`).join('') : '';
          return `
            <article class="card policy-card">
              <div class="policy-header">
                <h3 class="policy-title">${r.name}</h3>
                <span class="match-badge">${r.match_score}% Match</span>
              </div>
              <div class="price-row"><span>Coverage</span><span class="coverage">${covLabel}</span></div>
              <div class="price-row"><span>Premium</span><strong>₹${r.premium}/yr</strong></div>
              <ul class="benefits-list">${(r.reasons||[]).map(s => `<li>${s}</li>`).join('')}</ul>
              <details style="margin-top:8px;"><summary>Why this recommendation?</summary><ul>${breakdown}</ul></details>
              <div class="card-actions">
                <button class="btn btn-primary" data-view-policy="${r.policy_id}">View Policy</button>
                <a class="btn btn-secondary" href="comparison.html">Compare</a>
              </div>
            </article>
          `;
        }).join('');
        // ensure modal container exists
        if (!document.getElementById('policyModal')) {
          const modal = document.createElement('div');
          modal.id = 'policyModal';
          modal.className = 'modal';
          modal.style.display = 'none';
          modal.innerHTML = `<div class="modal-content"><button class="modal-close">×</button><div id="modalBody"></div></div>`;
          document.body.appendChild(modal);
        }
      } catch (err) {
        recommendationsContainer.innerHTML = `<div class="error">Error fetching recommendations: ${err.message}</div>`;
      }
    });
  }

  // Admin dashboard stats fetch
  const activePoliciesEl = document.getElementById('activePolicies');
  const totalPoliciesEl = document.getElementById('totalPolicies');
  const ADMIN_TOKEN = 'admin-secret';
  if (activePoliciesEl || totalPoliciesEl) {
    fetch('http://127.0.0.1:8001/api/admin/stats', { headers: { 'X-Admin-Token': ADMIN_TOKEN } })
      .then(r => r.json())
      .then(data => {
        if (activePoliciesEl && data.active_policies !== undefined) activePoliciesEl.textContent = data.active_policies;
        if (totalPoliciesEl && data.total_policies !== undefined) totalPoliciesEl.textContent = data.total_policies;
      })
      .catch(() => {
        if (activePoliciesEl) activePoliciesEl.textContent = '—';
        if (totalPoliciesEl) totalPoliciesEl.textContent = '—';
      });
  }

  // Admin tables population and actions
  const policiesTbody = document.getElementById('policiesTbody');
  const customersTbody = document.getElementById('customersTbody');
  const claimsTbody = document.getElementById('claimsTbody');

    if (policiesTbody) {
    fetch('http://127.0.0.1:8001/api/admin/policies', { headers: { 'X-Admin-Token': ADMIN_TOKEN } })
      .then(r => r.json())
      .then(data => {
        const rows = data.policies || [];
        policiesTbody.innerHTML = rows.map(p => `
          <tr>
            <td>${p.policy_id}</td>
            <td>${p.name}</td>
            <td>${p.type}</td>
            <td>₹${p.premium}/yr</td>
            <td>₹${p.coverage >= 100 ? (p.coverage/100) + 'L' : p.coverage + 'K'}</td>
            <td>—</td>
            <td>—</td>
            <td>${p.active==1? '<span class="tag status active">Active</span>':'<span class="tag status pending">Inactive</span>'}</td>
            <td><div class="table-actions"><button class="small-btn primary" data-edit="${p.policy_id}">Edit</button><button class="small-btn gold" data-pause="${p.policy_id}">Pause</button></div></td>
          </tr>
        `).join('');
      }).catch(()=>{policiesTbody.innerHTML='<tr><td colspan="9">Unable to load policies</td></tr>'});
  }

  if (customersTbody) {
    fetch('http://127.0.0.1:8001/api/admin/customers', { headers: { 'X-Admin-Token': ADMIN_TOKEN } })
      .then(r => r.json())
      .then(data => {
        const rows = data.customers || [];
        customersTbody.innerHTML = rows.map(c => `
          <tr>
            <td>${c.customer_id}</td>
            <td>${c.name}</td>
            <td>${c.email}</td>
            <td>${c.phone}</td>
            <td>—</td>
            <td>—</td>
            <td>—</td>
            <td><span class="tag status active">Active</span></td>
            <td><div class="table-actions"><button class="small-btn primary" data-viewc="${c.customer_id}">View</button></div></td>
          </tr>
        `).join('');
      }).catch(()=>{customersTbody.innerHTML='<tr><td colspan="9">Unable to load customers</td></tr>'});
  }

  if (claimsTbody) {
    fetch('http://127.0.0.1:8001/api/admin/claims', { headers: { 'X-Admin-Token': ADMIN_TOKEN } })
      .then(r => r.json())
      .then(data => {
        const rows = data.claims || [];
        claimsTbody.innerHTML = rows.map(cl => `
          <tr>
            <td>${cl.claim_id}</td>
            <td>${cl.customer_id}</td>
            <td>${cl.policy_id}</td>
            <td>—</td>
            <td>₹${cl.amount}</td>
            <td>—</td>
            <td>—</td>
            <td><span class="badge medium">—</span></td>
            <td><div class="table-actions"><button class="small-btn" data-claim-edit="${cl.claim_id}">Update</button></div></td>
          </tr>
        `).join('');
      }).catch(()=>{claimsTbody.innerHTML='<tr><td colspan="9">Unable to load claims</td></tr>'});
  }

  // Event delegation for admin actions
  document.body.addEventListener('click', async (e) => {
    const target = e.target;
    // view policy modal
    if (target.matches('[data-view-policy]')) {
      const pid = target.getAttribute('data-view-policy');
      const rec = window._lastRecs && window._lastRecs[pid];
      if (!rec) return alert('Policy data not available');
      const modal = document.getElementById('policyModal');
      const modalBody = modal.querySelector('#modalBody');
      modalBody.innerHTML = `
        <h3>${rec.name} — ${rec.type}</h3>
        <p><strong>Premium:</strong> ₹${rec.premium}/yr &nbsp; <strong>Coverage:</strong> ₹${rec.coverage >=100 ? (rec.coverage/100)+'L':rec.coverage+'K'}</p>
        <p>${rec.reasons ? rec.reasons.join('; ') : ''}</p>
        <div style="margin-top:12px;"><button class="btn buy-now" data-buy="${rec.policy_id}">Buy Now</button> <button class="btn secondary modal-close">Close</button></div>
      `;
      modal.style.display = 'block';
      return;
    }

    if (target.matches('.modal-close')) {
      const modal = target.closest('.modal'); if (modal) modal.style.display = 'none';
      return;
    }

    if (target.matches('[data-buy]')) {
      const pid = target.getAttribute('data-buy');
      const name = prompt('Your name:');
      if (!name) return alert('Name required');
      const email = prompt('Email address:');
      if (!email) return alert('Email required');
      try {
        const res = await fetch('http://127.0.0.1:8001/api/purchase', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ customer_name: name, customer_email: email, policy_id: pid }) });
        if (!res.ok) throw new Error('Purchase failed');
        const data = await res.json();
        alert('Purchase successful. Purchase ID: ' + data.purchase_id);
        document.getElementById('policyModal').style.display = 'none';
      } catch (err) { alert('Error: ' + err.message); }
      return;
    }
    if (target.matches('[data-pause]')) {
      const pid = target.getAttribute('data-pause');
      if (!confirm('Deactivate policy ' + pid + '?')) return;
      try {
        const res = await fetch(`http://127.0.0.1:8001/api/admin/policies/${pid}`, { method: 'DELETE', headers: { 'X-Admin-Token': ADMIN_TOKEN } });
        if (!res.ok) throw new Error('Failed');
        alert('Policy deactivated');
        location.reload();
      } catch (err) { alert('Error: ' + err.message); }
    }

    if (target.matches('[data-edit]')) {
      const pid = target.getAttribute('data-edit');
      const newPremium = prompt('Enter new premium (number) for ' + pid + ':');
      if (!newPremium) return;
      try {
        const res = await fetch(`http://127.0.0.1:8001/api/admin/policies/${pid}`, { method: 'PUT', headers: {'Content-Type':'application/json', 'X-Admin-Token': ADMIN_TOKEN}, body: JSON.stringify({premium: parseInt(newPremium,10)}) });
        if (!res.ok) throw new Error('Update failed');
        alert('Updated'); location.reload();
      } catch (err) { alert('Error: ' + err.message); }
    }

    if (target.matches('[data-claim-edit]')) {
      const cid = target.getAttribute('data-claim-edit');
      const newStatus = prompt('Set status for ' + cid + ' (Approved/Rejected/Pending):');
      if (!newStatus) return;
      try {
        const res = await fetch(`http://127.0.0.1:8001/api/admin/claims/${cid}`, { method: 'PUT', headers: {'Content-Type':'application/json', 'X-Admin-Token': ADMIN_TOKEN}, body: JSON.stringify({status: newStatus}) });
        if (!res.ok) throw new Error('Update failed');
        alert('Claim updated'); location.reload();
      } catch (err) { alert('Error: ' + err.message); }
    }
  });
});
