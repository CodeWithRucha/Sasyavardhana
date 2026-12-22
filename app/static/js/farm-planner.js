/**
 * Shared JavaScript for the farm planner and consultant pages
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize Bootstrap popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function(popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });


    // Password confirmation validation
    const passwordField = document.getElementById('password');
    const confirmPasswordField = document.getElementById('confirm_password');
    
    if (passwordField && confirmPasswordField) {
        confirmPasswordField.addEventListener('input', function() {
            if (passwordField.value !== confirmPasswordField.value) {
                confirmPasswordField.setCustomValidity("Passwords don't match");
            } else {
                confirmPasswordField.setCustomValidity('');
            }
        });
        
        passwordField.addEventListener('input', function() {
            if (passwordField.value !== confirmPasswordField.value) {
                confirmPasswordField.setCustomValidity("Passwords don't match");
            } else {
                confirmPasswordField.setCustomValidity('');
            }
        });
    }

    // Task checkbox handling
    // Handled by the farm details page itself; kept off here to avoid sending each update twice
    const taskCheckboxes = [];
    taskCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            const taskId = this.getAttribute('data-task-id');
            const scheduleId = this.getAttribute('data-schedule-id');
            const status = this.checked ? 'completed' : 'pending';
            
            // Update task status via API
            fetch(`/api/task/${scheduleId}/${taskId}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ status })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Update UI
                    const taskItem = document.querySelector(`.task-item[data-task-id="${taskId}"]`);
                    if (taskItem) {
                        if (status === 'completed') {
                            taskItem.classList.add('completed');
                        } else {
                            taskItem.classList.remove('completed');
                        }
                    }
                }
            })
            .catch(error => console.error('Error updating task status:', error));
        });
    });

    // Weather refresh button
    // Handled by the dashboard page itself
    const refreshWeatherBtn = null;
    if (refreshWeatherBtn) {
        refreshWeatherBtn.addEventListener('click', function() {
            const locationSpan = document.querySelector('.weather-location');
            const location = locationSpan ? locationSpan.textContent.trim() : '';
            
            if (location) {
                this.innerHTML = '<i class="fas fa-sync-alt fa-spin"></i>';
                
                fetch(`/api/weather/${location}`)
                    .then(response => response.json())
                    .then(data => {
                        // Reload the page to show updated weather
                        window.location.reload();
                    })
                    .catch(error => {
                        console.error('Error fetching weather data:', error);
                        this.innerHTML = '<i class="fas fa-sync-alt"></i>';
                    });
            }
        });
    }

    // PDF export button
    const exportPdfBtn = document.getElementById('exportPdfBtn');
    if (exportPdfBtn) {
        exportPdfBtn.addEventListener('click', function(e) {
            e.preventDefault();
            
            const originalText = this.innerHTML;
            this.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i> Generating...';
            this.disabled = true;
            
            fetch(this.href)
                .then(response => response.json())
                .then(data => {
                    this.innerHTML = originalText;
                    this.disabled = false;
                    
                    if (data.download_url) {
                        // Redirect to download URL
                        window.location.href = data.download_url;
                    } else {
                        alert('PDF generated successfully. You can download it now.');
                    }
                })
                .catch(error => {
                    console.error('Error generating PDF:', error);
                    this.innerHTML = originalText;
                    this.disabled = false;
                    alert('Error generating PDF. Please try again later.');
                });
        });
    }

    // Alert dismissal
    const alertsItems = document.querySelectorAll('[data-alert-id]');
    alertsItems.forEach(item => {
        item.addEventListener('click', function() {
            const alertId = this.getAttribute('data-alert-id');
            
            fetch(`/api/alerts/${alertId}/read`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.classList.remove('fw-bold');
                    
                    // Update alerts counter
                    const alertsBadge = document.querySelector('.alert-badge');
                    if (alertsBadge) {
                        const currentCount = parseInt(alertsBadge.textContent);
                        if (currentCount > 1) {
                            alertsBadge.textContent = currentCount - 1;
                        } else {
                            alertsBadge.style.display = 'none';
                        }
                    }
                }
            })
            .catch(error => console.error('Error marking alert as read:', error));
        });
    });

    // Farm layout preview in new farm form
    // Handled by the new farm page itself; kept off here to avoid duplicate requests
    const farmForm = null;
    if (farmForm) {
        const farmLength = document.getElementById('farm_length');
        const farmWidth = document.getElementById('farm_width');
        const plantWidthSpacing = document.getElementById('plant_width_spacing');
        const plantLengthSpacing = document.getElementById('plant_length_spacing');
        const grapeVariety = document.getElementById('grape_variety');
        
        // Auto-fill spacing based on grape variety
        if (grapeVariety) {
            grapeVariety.addEventListener('change', function() {
                const selectedOption = this.options[this.selectedIndex];
                const widthSpacing = selectedOption.getAttribute('data-width-spacing');
                const lengthSpacing = selectedOption.getAttribute('data-length-spacing');
                
                if (widthSpacing && lengthSpacing) {
                    plantWidthSpacing.value = widthSpacing;
                    plantLengthSpacing.value = lengthSpacing;
                    updateLayoutPreview();
                }
            });
        }
        
        // Update layout preview when dimensions change
        [farmLength, farmWidth, plantWidthSpacing, plantLengthSpacing].forEach(element => {
            if (element) {
                element.addEventListener('input', updateLayoutPreview);
            }
        });
        
        function updateLayoutPreview() {
            const layoutCanvas = document.getElementById('layoutCanvas');
            const layoutMessage = document.getElementById('layoutMessage');
            const layoutStats = document.getElementById('layoutStats');
            
            if (!layoutCanvas || !layoutMessage || !layoutStats) return;
            
            const length = parseFloat(farmLength.value) || 0;
            const width = parseFloat(farmWidth.value) || 0;
            const pws = parseFloat(plantWidthSpacing.value) || 0;
            const pls = parseFloat(plantLengthSpacing.value) || 0;
            
            if (length > 0 && width > 0 && pws > 0 && pls > 0) {
                // Show canvas and hide message
                layoutCanvas.style.display = 'block';
                layoutMessage.style.display = 'none';
                layoutStats.style.display = 'block';
                
                // Calculate farm layout
                const data = {
                    farmLength: length,
                    farmWidth: width,
                    plantWidthSpacing: pws,
                    plantLengthSpacing: pls
                };
                
                fetch('/api/farm/layout', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(data)
                })
                .then(response => response.json())
                .then(data => {
                    const layout = data.layout;
                    const totalPlants = document.getElementById('totalPlants');
                    const rowsCols = document.getElementById('rowsCols');
                    const utilizationRate = document.getElementById('utilizationRate');
                    const totalArea = document.getElementById('totalArea');
                    
                    // Update stats
                    if (totalPlants) totalPlants.textContent = layout.max_capacity;
                    if (rowsCols) rowsCols.textContent = `${layout.max_plants_length} × ${layout.max_plants_width}`;
                    if (utilizationRate) utilizationRate.textContent = `${layout.utilization.toFixed(1)}%`;
                    if (totalArea) totalArea.textContent = `${layout.total_area.toFixed(1)} m²`;
                    
                    // Draw layout preview
                    drawLayoutPreview(layout);
                })
                .catch(error => {
                    console.error('Error calculating layout:', error);
                    layoutCanvas.style.display = 'none';
                    layoutMessage.style.display = 'block';
                    layoutMessage.textContent = 'Error calculating layout';
                });
            } else {
                // Hide canvas and show message
                layoutCanvas.style.display = 'none';
                layoutMessage.style.display = 'block';
                layoutStats.style.display = 'none';
            }
        }
        
        function drawLayoutPreview(layout) {
            const canvas = document.getElementById('layoutCanvas');
            if (!canvas) return;
            
            const ctx = canvas.getContext('2d');
            
            // Set canvas dimensions
            const maxSize = 200;
            const aspectRatio = layout.total_area > 0 ? 
                Math.min(layout.used_width / layout.used_length, layout.used_length / layout.used_width) : 1;
            
            if (layout.used_width > layout.used_length) {
                canvas.width = maxSize;
                canvas.height = maxSize * aspectRatio;
            } else {
                canvas.height = maxSize;
                canvas.width = maxSize * aspectRatio;
            }
            
            // Clear canvas
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            
            // Calculate scales
            const canvasWidth = canvas.width;
            const canvasHeight = canvas.height;
            const scaleX = canvasWidth / layout.total_area * layout.used_length;
            const scaleY = canvasHeight / layout.total_area * layout.used_width;
            
            // Draw unused area (light green)
            ctx.fillStyle = '#e8f5e9';
            ctx.fillRect(0, 0, canvasWidth, canvasHeight);
            
            // Draw used area (darker green)
            ctx.fillStyle = '#81c784';
            ctx.fillRect(
                (canvasWidth - (layout.used_length * scaleX)) / 2,
                (canvasHeight - (layout.used_width * scaleY)) / 2,
                layout.used_length * scaleX,
                layout.used_width * scaleY
            );
            
            // Draw plants
            const plantRadius = Math.min(2, 
                Math.min(
                    (layout.used_length * scaleX) / (layout.max_plants_length * 4),
                    (layout.used_width * scaleY) / (layout.max_plants_width * 4)
                )
            );
            
            ctx.fillStyle = '#2e7d32';
            
            const startX = (canvasWidth - (layout.used_length * scaleX)) / 2;
            const startY = (canvasHeight - (layout.used_width * scaleY)) / 2;
            
            for (let row = 0; row < layout.max_plants_width; row++) {
                for (let col = 0; col < layout.max_plants_length; col++) {
                    const x = startX + (col * layout.plant_length_spacing + layout.plant_length_spacing/2) * scaleX;
                    const y = startY + (row * layout.plant_width_spacing + layout.plant_width_spacing/2) * scaleY;
                    
                    ctx.beginPath();
                    ctx.arc(x, y, plantRadius, 0, Math.PI * 2);
                    ctx.fill();
                }
            }
        }
    }
});
