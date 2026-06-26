$(document).ready(function(){
    var hoursColumnNumber = 6;
    var minutesColumnNumber = 4;
    var minutesStep = 5;
    
    $(document).on('click', '.time .time-btn', function(){
      let $btn = $(this);
      if ($btn.hasClass('active')){
        console.log('chiusura');
        timePickerClose();
      } else {
        console.log('apertura');
        if ($('.time-picker').hasClass('active')){
          timePickerClose(function(){
            $btn.addClass('active');
            timePickerOpen();
          });
        } else {
          $btn.addClass('active');
          timePickerOpen();
        }
      }
    });
    
    $(document).on('click', '.time-picker .item', function(){
      if (!$(this).hasClass('active')){
        $('.item.active').removeClass('active');
        $(this).addClass('active');
        let value = $(this).text();
        $('.time-btn.active').text(value);
        timePickerClose();
      }
    });
    
    function timePickerOpen(){
      let html = "";
      switch($('.time-btn.active').attr('id')){
        case 'hours':
          for (let i = 0; i < 24; i++){
            if (i % 6 == 0){
              if(i != 0){
                html += '</div>';
              } 
              html += '<div class="row pb-2">';
            }
            let value = '0' + i;
            html += '<div class="col"><span class="item">' + value.substr(-2) + '</span></div>';
          }
          break;
        case 'minutes':
          for (let i = 0; i < 60; i += minutesStep){
            if (i % minutesColumnNumber == 0){
              if(i != 0){
                html += '</div>';
              } 
              html += '<div class="row pb-2">';
            }
            let value = '0' + i;
            html += '<div class="col"><span class="item">' + value.substr(-2) + '</span></div>';
          }
          break;
      }
      html += '</div>';
      $('.time-picker').html(html);
      $('.time-picker .row:last-child').removeClass('pb-2');
      $('.time-picker').addClass('active');
    }
    
    function timePickerClose(callback = false){
      $('.time-btn.active').removeClass('active');
      $('.time-picker').removeClass('active');
      if (callback){
        setTimeout(function(){
          callback();
        }, getDurationInMs($('.time-picker').css('transition-duration')));
      }
    }
    
    function getDurationInMs(transitionDuration){
      return parseFloat(transitionDuration.substr(0, transitionDuration.indexOf('s'))) * 1000;
    }
  });